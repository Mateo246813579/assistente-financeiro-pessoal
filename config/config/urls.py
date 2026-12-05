
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views

from principal import views


urlpatterns = [
    # Administração
    path('admin/', admin.site.urls),

    # Página inicial
    path('', views.home, name='home'),

    # Cadastro de usuários
    path('cadastro/', views.cadastro, name='cadastro'),

    # Login
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='principal/login.html'
        ),
        name='login'
    ),

    # Logout
    path(
        'sair/',
        auth_views.LogoutView.as_view(
            next_page='login'
        ),
        name='logout'
    ),

    # Configurações financeiras
    path('ajustes/', views.ajustes, name='ajustes'),

    # Editar categoria
    path(
        'categorias/<int:categoria_id>/editar/',
        views.editar_categoria,
        name='editar_categoria'
    ),

    # Excluir categoria
    path(
        'categorias/<int:categoria_id>/excluir/',
        views.excluir_categoria,
        name='excluir_categoria'
    ),

    # Excluir renda
    path(
        'rendas/<int:renda_id>/excluir/',
        views.excluir_renda,
        name='excluir_renda'
    ),
    
    # Cadastrar despesas
    path(
        'despesas/nova/',
        views.nova_despesa,
        name='nova_despesa'
    ),

    # Acessar projeções
    path(
        'projecoes/',
        views.projecoes,
        name='projecoes'
    ),

    # Editar despesa
    path(
        'despesas/<int:despesa_id>/editar/',
        views.editar_despesa,
        name='editar_despesa'
    ),

    # Excluir despesa
    path(
        'despesas/<int:despesa_id>/excluir/',
        views.excluir_despesa,
        name='excluir_despesa'
    ),
]
