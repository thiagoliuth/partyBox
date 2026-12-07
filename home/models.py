from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.urls import reverse

class Categoria(models.Model):
    class CategoriaType(models.TextChoices):
        MUSICA = "musica", "Música"
        TEATRO = "teatro", "Teatro"
        DANCA = "danca", "Dança"
        CULINARIA = "culinaria", "Culinária"
        ESPORTE = "esporte", "Esporte"
        ARTE = "arte", "Arte"
        FESTA = "festa", "Festa"
        RAVE = "rave", "Rave"
        PALESTRA = "palestra", "Palestra e Workshop"
        CULTURA_POPULAR = "cultura_popular", "Cultura Popular"
        FEIRA = "feira", "Feira"
        CINEMA = "cinema", "Cinema"
        INFANTIL = "infantil", "Infantil"
        OUTROS = "outros", "Outros"


    tipo = models.CharField(max_length=20, choices=CategoriaType.choices, unique=True)

    class Meta:
        ordering = ["tipo"]
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"

    def __str__(self):
        return self.get_tipo_display()


class Usuario(AbstractUser):
    email = models.EmailField(unique=True)
    data_nascimento = models.DateField(null=True, blank=True)
    bio = models.TextField(blank=True)

    class Meta:
        ordering = ["username"]
        verbose_name = "Usuário"
        verbose_name_plural = "Usuários"

    def __str__(self):
        return self.get_full_name() or self.username


class InteracaoEvento(models.Model):
    OPCOES_NOTA = range(1, 11)

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    evento = models.ForeignKey("Evento", on_delete=models.CASCADE)
    # Store each half-star as one unit so all permitted values are exact.
    meias_estrelas = models.PositiveSmallIntegerField(
        "Meias estrelas", validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    interacted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "evento"], name="unique_user_evento_interaction"
            ),
            models.CheckConstraint(
                condition=models.Q(meias_estrelas__in=range(1, 11)),
                name="interacao_evento_nota_valida",
            ),
        ]


class Evento(models.Model):
    idEvento = models.AutoField(primary_key=True)
    nome = models.CharField(max_length=120)
    descricao = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)
    dataEvento = models.DateField("Data do evento")
    horarioEvento = models.TimeField("Horário do evento")
    siglaEstado = models.CharField("Estado", max_length=2)
    cidade = models.CharField(max_length=80)
    bairro = models.CharField(max_length=80)
    rua = models.CharField(max_length=80)
    numero = models.CharField(max_length=10)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos",
    )
    totalVotos = models.PositiveIntegerField(default=0)
    mediaClassificacao = models.FloatField(default=0.0)
    ehPago = models.BooleanField("O evento é pago?", default=False)
    ehPublico = models.BooleanField("O evento é público?", default=True)
    linkSite = models.URLField(blank=True, null=True)
    linkInstagram = models.URLField(blank=True, null=True)
    cupom_codigo = models.CharField("Código do cupom", max_length=30, blank=True)
    cupom_descricao = models.CharField("Descrição do cupom", max_length=120, blank=True)
    cupom_dataExpiracao = models.DateField("Validade do cupom", blank=True, null=True)
    thumbnail = models.ImageField(upload_to="thumbnails/", blank=True, null=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="eventos"
    )

    class Meta:
        verbose_name = "Evento"
        verbose_name_plural = "Eventos"

    @property
    def cupom_valido(self):
        if not self.cupom_codigo:
            return False
        validade = self.cupom_dataExpiracao or self.dataEvento
        return validade >= timezone.localdate()

    def __str__(self):
        return self.nome

    def get_absolute_url(self):
        return reverse("evento_detalhe", args=[self.pk])

    @property
    def endereco(self):
        return f"{self.rua}, {self.numero} - {self.bairro}, {self.cidade} - {self.siglaEstado}"

class EventoImage(models.Model):
    image = models.ImageField(upload_to="evento_images/")
    evento = models.ForeignKey(
        Evento, on_delete=models.CASCADE, related_name="evento_images"
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Imagem de evento"
        verbose_name_plural = "Imagens de evento"
        constraints = [
            models.UniqueConstraint(
                fields=["image", "evento"], name="unique_image_evento"
            )
        ]

    def __str__(self):
        return f"Imagem de {self.evento.nome}"


class Mensagem(models.Model):
    titulo = models.CharField(max_length=120)
    conteudo = models.TextField()
    autor = models.CharField(max_length=80, default="Anônimo")
    criada_em = models.DateTimeField(auto_now_add=True)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mensagens",
    )

    class Meta:
        ordering = ["-criada_em"]
        verbose_name = "Mensagem"
        verbose_name_plural = "Mensagens"

    def __str__(self):
        return self.titulo
