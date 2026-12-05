
from django.contrib import admin
from .models import Categoria, RendaMensal, Despesa, Parcela


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'usuario', 'criado_em')
    search_fields = ('nome', 'usuario__username')


@admin.register(RendaMensal)
class RendaMensalAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'mes', 'ano', 'valor')
    list_filter = ('ano', 'mes')
    search_fields = ('usuario__username',)


@admin.register(Despesa)
class DespesaAdmin(admin.ModelAdmin):
    list_display = (
        'descricao',
        'usuario',
        'categoria',
        'valor_total',
        'data_compra',
        'quantidade_parcelas'
    )
    list_filter = ('data_compra', 'categoria')
    search_fields = ('descricao', 'usuario__username')


@admin.register(Parcela)
class ParcelaAdmin(admin.ModelAdmin):
    list_display = ('despesa', 'numero', 'valor', 'data_vencimento')
    list_filter = ('data_vencimento',)
