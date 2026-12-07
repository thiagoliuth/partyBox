from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("sobre/", views.sobre, name="sobre"),
    path("eventos/", views.evento_list, name="eventos"),
    path("meus-eventos/", views.meus_eventos, name="meus_eventos"),
    path("meus-eventos/<int:pk>/editar/", views.editar_evento, name="editar_evento"),
    path("meus-eventos/<int:pk>/excluir/", views.excluir_evento, name="excluir_evento"),
    path("cadastrar-evento/", views.cadastrar_evento, name="cadastrar_evento"),
    path(
        "entrar/",
        views.MuralLoginView.as_view(template_name="home/index.html"),
        name="login",
    ),
    path("sair/", LogoutView.as_view(), name="logout"),
    path("criar-conta/", views.cadastro, name="cadastro"),
    path("eventos/<int:pk>/", views.evento_detalhe, name="evento_detalhe"),
    path("eventos/<int:pk>/avaliar/", views.avaliar_evento, name="avaliar_evento"),
]
