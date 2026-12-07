from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.db.models import Avg, Case, Count, F, When
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import EventoForm, UsuarioCreationForm
from .models import Categoria, Evento, InteracaoEvento


def _eventos_por_localidade(request):
    eventos = Evento.objects.select_related("categoria", "usuario")
    pares = eventos.exclude(cidade="").exclude(siglaEstado="").values_list(
        "cidade", "siglaEstado"
    ).order_by("cidade", "siglaEstado").distinct()
    todas = "Todas as localidades"
    localidades = [{"valor": "", "rotulo": todas}]
    selecionada = ""
    nome = todas
    pedida = request.GET.get("localidade", "")
    for cidade, estado in pares:
        # Preserve the city/state boundary even for text containing '%' or '|'.
        valor = "|".join(parte.replace("%", "%25").replace("|", "%7C") for parte in (cidade, estado))
        rotulo = f"{cidade} – {estado}"
        localidades.append({"valor": valor, "rotulo": rotulo})
        if pedida == valor:
            selecionada = valor
            nome = rotulo
            eventos = eventos.filter(cidade=cidade, siglaEstado=estado)

    return eventos, {
        "localidades": localidades,
        "localidade_selecionada": selecionada,
        "localidade_nome": nome,
    }


def _mural_context(request):
    eventos, localidade = _eventos_por_localidade(request)
    hoje = timezone.localdate()
    sabado = hoje + timedelta(days=5 - hoje.weekday())
    domingo = sabado + timedelta(days=1)
    futuros = list(eventos.filter(dataEvento__gte=hoje).order_by("dataEvento", "horarioEvento", "pk"))
    destaque = futuros[0] if futuros else None
    if destaque:
        limite_foto = destaque.dataEvento + timedelta(days=7)
        destaque = next(
            (evento for evento in futuros if evento.thumbnail and evento.dataEvento <= limite_foto),
            destaque,
        )

    return {
        **localidade,
        "eventos": eventos,
        "hoje": hoje,
        "categorias": Categoria.objects.filter(pk__in=eventos.order_by().values("categoria_id")),
        "destaque": destaque,
        # Keep all real weekend events even when one is also featured.
        "eventos_fim_de_semana": [
            evento for evento in futuros if sabado <= evento.dataEvento <= domingo
        ],
        "proximos_eventos": [
            evento for evento in futuros
            if not sabado <= evento.dataEvento <= domingo and evento != destaque
        ],
    }


class MuralLoginView(LoginView):
    def get_context_data(self, **kwargs):
        return {**_mural_context(self.request), **super().get_context_data(**kwargs)}


def index(request):
    return render(request, "home/index.html", _mural_context(request))


def sobre(request):
    return render(request, "home/sobre.html")


def evento_list(request):
    q = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "")
    ordem = request.GET.get("ordem", "data")
    hoje = timezone.localdate()

    eventos, localidade = _eventos_por_localidade(request)
    if q:
        eventos = eventos.filter(nome__icontains=q)
    if categoria_id.isdecimal():
        eventos = eventos.filter(categoria_id=categoria_id)

    if ordem == "data":
        eventos = eventos.order_by(
            Case(When(dataEvento__gte=hoje, then=0), default=1),
            Case(When(dataEvento__gte=hoje, then="dataEvento")),
            Case(When(dataEvento__gte=hoje, then="horarioEvento")),
            "-dataEvento", "-horarioEvento", "pk",
        )
    else:
        ordem = "alfabetica"
        eventos = eventos.order_by("nome", "pk")

    return render(
        request,
        "home/eventos.html",
        {
            **localidade,
            "eventos": eventos,
            "categorias": Categoria.objects.all(),
            "hoje": hoje,
            "q": q,
            "categoria_selecionada": categoria_id,
            "ordem": ordem,
        },
    )


@login_required
def meus_eventos(request):
    ordem = request.GET.get("ordem", "nome")
    ordenacoes = {
        "nome": ("nome", "pk"),
        "data": ("dataEvento", "horarioEvento", "pk"),
    }
    if ordem not in ordenacoes:
        ordem = "nome"
    eventos = (
        Evento.objects.filter(usuario=request.user)
        .select_related("categoria")
        .order_by(*ordenacoes[ordem])
    )
    hoje = timezone.localdate()
    futuros, encerrados = [], []
    for evento in eventos:
        (futuros if evento.dataEvento >= hoje else encerrados).append(evento)
    return render(
        request,
        "home/meus_eventos.html",
        {
            "eventos": eventos,
            "ordem": ordem,
            "hoje": hoje,
            "eventos_futuros": futuros,
            "eventos_encerrados": encerrados,
        },
    )


@login_required
def editar_evento(request, pk):
    evento = get_object_or_404(Evento, pk=pk, usuario=request.user)
    if request.method == "POST":
        form = EventoForm(request.POST, request.FILES, instance=evento, prefix="editar")
        if form.is_valid():
            evento = form.save(commit=False)
            # Edits must not overwrite a rating updated since the event was loaded.
            evento.save(update_fields=form.Meta.fields)
            form.salvar_imagens(evento)
            messages.success(request, "Evento atualizado com sucesso.")
            return redirect("meus_eventos")
    else:
        form = EventoForm(instance=evento, prefix="editar")
    return render(request, "home/editar_evento.html", {"form": form, "evento": evento})


@login_required
@require_POST
def excluir_evento(request, pk):
    evento = get_object_or_404(Evento, pk=pk, usuario=request.user)
    evento.delete()
    messages.success(request, "Evento excluído com sucesso.")
    return redirect("meus_eventos")


@login_required
def cadastrar_evento(request):
    if request.method != "POST":
        return redirect(f"{reverse('index')}#cadastro-evento")

    form = EventoForm(request.POST, request.FILES)
    if form.is_valid():
        evento = form.save(commit=False)
        evento.usuario = request.user
        evento.save()
        form.salvar_imagens(evento)
        return redirect("index")

    return render(request, "home/index.html", {**_mural_context(request), "evento_form": form})


def cadastro(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method != "POST":
        return redirect(f"{reverse('index')}#modal-cadastro")

    form = UsuarioCreationForm(request.POST)
    if form.is_valid():
        usuario = form.save()
        login(request, usuario)
        return redirect("index")

    return render(
        request,
        "home/index.html",
        {**_mural_context(request), "cadastro_form": form},
    )


def evento_detalhe(request, pk):
    evento = get_object_or_404(Evento.objects.select_related("categoria", "usuario"), pk=pk)
    encerrado = evento.dataEvento < timezone.localdate()
    imagens = [evento.thumbnail] if evento.thumbnail else []
    imagens += [item.image for item in evento.evento_images.order_by("criado_em")]
    voto_atual = None
    if encerrado and request.user.is_authenticated:
        voto_atual = (
            InteracaoEvento.objects.filter(evento=evento, user=request.user)
            .values_list("meias_estrelas", flat=True)
            .first()
        )
    return render(
        request,
        "home/evento_detalhe.html",
        {
            "evento": evento,
            "encerrado": encerrado,
            "imagens": imagens,
            "voto_atual": voto_atual,
            "nota_atual": voto_atual / 2 if voto_atual is not None else None,
            "opcoes_nota": [(valor, valor / 2) for valor in InteracaoEvento.OPCOES_NOTA],
        },
    )


@login_required
@require_POST
def avaliar_evento(request, pk):
    voto = request.POST.get("voto", "")
    if voto not in map(str, InteracaoEvento.OPCOES_NOTA):
        return HttpResponseBadRequest("Escolha uma nota de meia estrela a cinco estrelas.")

    evento = Evento.objects.filter(pk=pk)
    with transaction.atomic():
        # Write first to serialize voting before counting, including on SQLite.
        encerrado = evento.filter(dataEvento__lt=timezone.localdate())
        if not encerrado.update(dataEvento=F("dataEvento")):
            get_object_or_404(evento)
            return redirect("evento_detalhe", pk=pk)

        InteracaoEvento.objects.update_or_create(
            evento_id=pk, user=request.user, defaults={"meias_estrelas": int(voto)}
        )
        votos = InteracaoEvento.objects.filter(evento_id=pk).aggregate(
            total=Count("pk"), media=Avg("meias_estrelas"),
        )
        evento.update(totalVotos=votos["total"], mediaClassificacao=votos["media"] / 2)

    return redirect(f"{reverse('evento_detalhe', args=[pk])}#avaliacao")
