from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Evento, Usuario, EventoImage

class MultipleImageInput(forms.FileInput):
    allow_multiple_selected = True

class MultipleImageField(forms.ImageField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleImageInput(attrs={"class": "form-control form-file", "accept": "image/*"}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        limpar_uma = super().clean
        if isinstance(data, (list, tuple)):
            return [limpar_uma(item, initial) for item in data]
        return [limpar_uma(data, initial)] if data else []


class EventoForm(forms.ModelForm):
    imagens = MultipleImageField(label="Adicionar imagens", required=False)
    remover_imagens = forms.ModelMultipleChoiceField(
        label="Remover imagens",
        queryset=EventoImage.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categoria"].empty_label = "Seleciona uma categoria"
        if self.instance.pk:
            self.fields["remover_imagens"].queryset = self.instance.evento_images.all()
        else:
            del self.fields["remover_imagens"]

    class Meta:
        model = Evento
        fields = [
            'nome',
            'descricao',
            'dataEvento',
            'horarioEvento',
            'siglaEstado',
            'cidade',
            'bairro',
            'rua',
            'numero',
            'categoria',
            'ehPago',
            'ehPublico',
            'linkSite',
            'linkInstagram',
            'thumbnail',
            'cupom_codigo',
            'cupom_descricao',
            'cupom_dataExpiracao',
        ]
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex.: Festival de música'}),
            'descricao': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Conte um pouco sobre o evento'}),
            'dataEvento': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-control', 'type': 'date'}),
            'horarioEvento': forms.TimeInput(format='%H:%M', attrs={'class': 'form-control', 'type': 'time'}),
            'siglaEstado': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 2, 'placeholder': 'SP'}),
            'cidade': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Cidade'}),
            'bairro': forms.TextInput(attrs={'class': 'form-control'}),
            'rua': forms.TextInput(attrs={'class': 'form-control'}),
            'numero': forms.TextInput(attrs={'class': 'form-control'}),
            'categoria': forms.Select(attrs={'class': 'form-control'}),
            'ehPago': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'ehPublico': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'linkSite': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://'}),
            'linkInstagram': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://'}),
            'cupom_codigo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex.: PARTYBOX10'}),
            'cupom_descricao': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex.: 10% de desconto na entrada até as 20h'}),
            'cupom_dataExpiracao': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'thumbnail': forms.ClearableFileInput(attrs={'class': 'form-control form-file'}),
        }

    def clean(self):
        dados = super().clean()
        if dados.get("cupom_codigo") and not dados.get("cupom_descricao"):
            self.add_error("cupom_descricao", "Explique o que o cupom oferece")
        return dados

    def salvar_imagens(self, evento):
        for imagem in self.cleaned_data.get("imagens", []):
            EventoImage.objects.create(evento=evento, image=imagem)
        for imagem in self.cleaned_data.get("remover_imagens", []):
            imagem.image.delete(save=False)
            imagem.delete()


class UsuarioCreationForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        label="E-mail",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "seu@email.com"}),
    )
    data_nascimento = forms.DateField(
        required=False,
        label="Data de nascimento",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )

    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ("username", "email", "data_nascimento")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Seu nome de usuário"}
        )
        self.fields["password1"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Crie uma senha"}
        )
        self.fields["password2"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Repita a senha"}
        )