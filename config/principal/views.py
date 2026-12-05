
import re
import calendar
from datetime import date

from django.db import transaction
from decimal import Decimal

from django.urls import reverse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    CadastroUsuarioForm,
    RendaMensalForm,
    CategoriaForm,
    DespesaForm
)

from .models import RendaMensal, Parcela, Categoria, Despesa


# ==========================================
# DASHBOARD PRINCIPAL
# ==========================================

@login_required
def home(request):

    hoje = timezone.localdate()

    renda = RendaMensal.objects.filter(
        usuario=request.user,
        ano=hoje.year,
        mes=hoje.month
    ).first()

    total_gastos = Parcela.objects.filter(
        despesa__usuario=request.user,
        data_vencimento__year=hoje.year,
        data_vencimento__month=hoje.month
    ).aggregate(
        total=Sum('valor')
    )['total'] or Decimal('0.00')

    if renda:
        saldo = renda.valor - total_gastos

        if renda.valor > 0:
            percentual_gasto = (
                total_gastos * Decimal('100') / renda.valor
            ).quantize(Decimal('0.1'))

            percentual_barra = min(
                percentual_gasto,
                Decimal('100')
            )
        else:
            percentual_gasto = None
            percentual_barra = Decimal('0')

        orcamento_excedido = total_gastos > renda.valor

    else:
        saldo = None
        percentual_gasto = None
        percentual_barra = Decimal('0')
        orcamento_excedido = False

    meses = [
        'Janeiro', 'Fevereiro', 'Março',
        'Abril', 'Maio', 'Junho',
        'Julho', 'Agosto', 'Setembro',
        'Outubro', 'Novembro', 'Dezembro'
    ]

    contexto = {
        'renda': renda,
        'total_gastos': total_gastos,
        'saldo': saldo,
        'renda_configurada': renda is not None,
        'orcamento_excedido': orcamento_excedido,
        'percentual_gasto': percentual_gasto,
        'percentual_barra': percentual_barra,
        'mes_atual': meses[hoje.month - 1],
        'ano_atual': hoje.year,
    }

    return render(
        request,
        'principal/home.html',
        contexto
    )


# ==========================================
# CADASTRO DE USUÁRIOS
# ==========================================

def cadastro(request):

    if request.method == 'POST':
        form = CadastroUsuarioForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('login')

    else:
        form = CadastroUsuarioForm()

    return render(
        request,
        'principal/cadastro.html',
        {'form': form}
    )


# ==========================================
# CONFIGURAÇÕES FINANCEIRAS
# ==========================================

@login_required
def ajustes(request):

    hoje = timezone.localdate()

    renda_form = RendaMensalForm(
        initial={
            'mes': hoje.month,
            'ano': hoje.year
        }
    )

    categoria_form = CategoriaForm()

    # Processamento dos formulários
    if request.method == 'POST':

        acao = request.POST.get('acao')

        # CADASTRAR OU ATUALIZAR RENDA
        if acao == 'renda':

            renda_form = RendaMensalForm(request.POST)

            if renda_form.is_valid():

                mes = renda_form.cleaned_data['mes']
                ano = renda_form.cleaned_data['ano']

                renda_existente = RendaMensal.objects.filter(
                    usuario=request.user,
                    mes=mes,
                    ano=ano
                ).first()

                if renda_existente:

                    renda_existente.valor = renda_form.cleaned_data['valor']
                    renda_existente.save(update_fields=['valor'])

                    messages.success(
                        request,
                        'Renda mensal atualizada com sucesso!'
                    )

                else:

                    renda = renda_form.save(commit=False)
                    renda.usuario = request.user
                    renda.save()

                    messages.success(
                        request,
                        'Renda mensal cadastrada com sucesso!'
                    )

                return redirect('ajustes')

        # CADASTRAR CATEGORIA
        elif acao == 'categoria':

            categoria_form = CategoriaForm(request.POST)

            if categoria_form.is_valid():

                nome = categoria_form.cleaned_data['nome']

                categoria_existente = Categoria.objects.filter(
                    usuario=request.user,
                    nome__iexact=nome
                ).exists()

                if categoria_existente:

                    categoria_form.add_error(
                        'nome',
                        'Você já possui uma categoria com esse nome.'
                    )

                else:

                    categoria = categoria_form.save(commit=False)
                    categoria.usuario = request.user
                    categoria.save()

                    messages.success(
                        request,
                        'Categoria cadastrada com sucesso!'
                    )

                    return redirect('ajustes')

    # Listar somente os dados do usuário autenticado
    rendas = RendaMensal.objects.filter(
        usuario=request.user
    ).order_by('-ano', '-mes')

    categorias = Categoria.objects.filter(
        usuario=request.user
    ).order_by('nome')

    contexto = {
        'renda_form': renda_form,
        'categoria_form': categoria_form,
        'rendas': rendas,
        'categorias': categorias,
    }

    return render(
        request,
        'principal/ajustes.html',
        contexto
    )


# ==========================================
# EDITAR CATEGORIA
# ==========================================

@login_required
def editar_categoria(request, categoria_id):

    categoria = get_object_or_404(
        Categoria,
        id=categoria_id,
        usuario=request.user
    )

    if request.method == 'POST':

        form = CategoriaForm(
            request.POST,
            instance=categoria
        )

        if form.is_valid():

            nome = form.cleaned_data['nome']

            duplicada = Categoria.objects.filter(
                usuario=request.user,
                nome__iexact=nome
            ).exclude(
                id=categoria.id
            ).exists()

            if duplicada:

                form.add_error(
                    'nome',
                    'Você já possui outra categoria com esse nome.'
                )

            else:

                form.save()

                messages.success(
                    request,
                    'Categoria atualizada com sucesso!'
                )

                return redirect('ajustes')

    else:

        form = CategoriaForm(instance=categoria)

    return render(
        request,
        'principal/editar_categoria.html',
        {
            'form': form,
            'categoria': categoria
        }
    )


# ==========================================
# EXCLUIR CATEGORIA
# ==========================================

@login_required
@require_POST
def excluir_categoria(request, categoria_id):

    categoria = get_object_or_404(
        Categoria,
        id=categoria_id,
        usuario=request.user
    )

    if categoria.despesas.exists():

        messages.error(
            request,
            'Esta categoria possui despesas vinculadas. '
            'Reclassifique essas despesas antes de excluí-la.'
        )

    else:

        categoria.delete()

        messages.success(
            request,
            'Categoria excluída com sucesso!'
        )

    return redirect('ajustes')

# ==========================================
# EXCLUIR RENDA MENSAL
# ==========================================

@login_required
@require_POST
def excluir_renda(request, renda_id):

    renda = get_object_or_404(
        RendaMensal,
        id=renda_id,
        usuario=request.user
    )

    mes = renda.mes
    ano = renda.ano

    renda.delete()

    messages.success(
        request,
        f'Renda de {mes:02d}/{ano} excluída com sucesso!'
    )

    return redirect('ajustes')


# ==========================================
# CADASTRAR NOVA DESPESA
# ==========================================

@login_required
def nova_despesa(request):

    if request.method == 'POST':

        form = DespesaForm(
            request.POST,
            usuario=request.user
        )

        if form.is_valid():

            with transaction.atomic():

                # Salvar a despesa
                despesa = form.save(commit=False)
                despesa.usuario = request.user
                despesa.save()

                # Converter o valor total para centavos
                valor_centavos = int(
                    despesa.valor_total * 100
                )

                quantidade = despesa.quantidade_parcelas

                # Dividir o valor sem perder centavos
                valor_base, resto = divmod(
                    valor_centavos,
                    quantidade
                )

                parcelas = []

                data_compra = despesa.data_compra

                # Gerar todas as parcelas
                for i in range(quantidade):

                    # Distribuir os centavos restantes
                    valor_parcela_centavos = (
                        valor_base + (1 if i < resto else 0)
                    )

                    valor_parcela = (
                        Decimal(valor_parcela_centavos)
                        / Decimal('100')
                    )

                    # Calcular mês e ano da parcela
                    indice_mes = (
                        data_compra.year * 12
                        + data_compra.month - 1
                        + i
                    )

                    ano, mes_zero = divmod(
                        indice_mes,
                        12
                    )

                    mes = mes_zero + 1

                    # Manter o dia original, respeitando
                    # a quantidade de dias de cada mês
                    dia = min(
                        data_compra.day,
                        calendar.monthrange(ano, mes)[1]
                    )

                    data_vencimento = date(
                        ano,
                        mes,
                        dia
                    )

                    parcelas.append(
                        Parcela(
                            despesa=despesa,
                            numero=i + 1,
                            valor=valor_parcela,
                            data_vencimento=data_vencimento
                        )
                    )

                # Salvar todas as parcelas de uma vez
                Parcela.objects.bulk_create(parcelas)

            messages.success(
                request,
                f'Despesa "{despesa.descricao}" cadastrada '
                f'com sucesso! {quantidade} parcela(s) gerada(s).'
            )

            return redirect('home')

    else:

        form = DespesaForm(usuario=request.user)

    return render(
        request,
        'principal/nova_despesa.html',
        {'form': form}
    )



# ==========================================
# PROJEÇÕES FINANCEIRAS DOS PRÓXIMOS 12 MESES
# ==========================================

@login_required
def projecoes(request):

    hoje = timezone.localdate()

    nomes_meses = [
        'Janeiro', 'Fevereiro', 'Março',
        'Abril', 'Maio', 'Junho',
        'Julho', 'Agosto', 'Setembro',
        'Outubro', 'Novembro', 'Dezembro'
    ]

    meses = []
    mapa_meses = {}
    mapa_categorias = {}

    # Criar os 12 meses de projeção
    for i in range(12):

        indice_mes = (
            hoje.year * 12 + hoje.month - 1 + i
        )

        ano, mes_zero = divmod(indice_mes, 12)
        mes = mes_zero + 1

        registro = {
            'ano': ano,
            'mes': mes,
            'nome': nomes_meses[mes - 1],
            'chave': f'{ano}-{mes:02d}',
            'total': Decimal('0.00'),
            'categorias': []
        }

        meses.append(registro)

        chave = (ano, mes)

        mapa_meses[chave] = registro
        mapa_categorias[chave] = {}

    # Definir período de consulta
    data_inicio = date(hoje.year, hoje.month, 1)

    indice_final = (
        hoje.year * 12 + hoje.month - 1 + 12
    )

    ano_final, mes_final_zero = divmod(
        indice_final, 12
    )

    data_final = date(
        ano_final,
        mes_final_zero + 1,
        1
    )

    # Buscar parcelas e suas respectivas compras e categorias
    parcelas = (
        Parcela.objects.filter(
            despesa__usuario=request.user,
            data_vencimento__gte=data_inicio,
            data_vencimento__lt=data_final
        )
        .select_related(
            'despesa',
            'despesa__categoria'
        )
        .order_by(
            'data_vencimento',
            'despesa__descricao'
        )
    )

    # Agrupar parcelas por mês e categoria
    for parcela in parcelas:

        ano = parcela.data_vencimento.year
        mes = parcela.data_vencimento.month

        chave = (ano, mes)

        registro = mapa_meses.get(chave)

        if not registro:
            continue

        despesa = parcela.despesa
        categoria = despesa.categoria

        registro['total'] += parcela.valor

        # Criar categoria caso ainda não exista
        if categoria.id not in mapa_categorias[chave]:

            mapa_categorias[chave][categoria.id] = {
                'nome': categoria.nome,
                'total': Decimal('0.00'),
                'despesas': []
            }

        grupo = mapa_categorias[chave][categoria.id]

        grupo['total'] += parcela.valor

        # Adicionar detalhes da compra
        grupo['despesas'].append({
            'id': despesa.id,
            'descricao': despesa.descricao,
            'valor_total': despesa.valor_total,
            'valor_parcela': parcela.valor,
            'numero_parcela': parcela.numero,
            'quantidade_parcelas': despesa.quantidade_parcelas,
            'data_vencimento': parcela.data_vencimento,
        })

    # Transferir categorias agrupadas para os meses
    for mes in meses:

        chave = (mes['ano'], mes['mes'])

        mes['categorias'] = sorted(
            mapa_categorias[chave].values(),
            key=lambda categoria: categoria['nome'].casefold()
        )

    # Selecionar o mês escolhido pelo usuário
    chave_selecionada = request.GET.get('mes')

    mes_selecionado = next(
        (
            item for item in meses
            if item['chave'] == chave_selecionada
        ),
        meses[0]
    )

    contexto = {
        'meses': meses,
        'mes_selecionado': mes_selecionado,
        'mes_atual': nomes_meses[hoje.month - 1],
        'ano_atual': hoje.year,
    }

    return render(
        request,
        'principal/projecoes.html',
        contexto
    )

# ==========================================
# REGERAR PARCELAS DE UMA DESPESA
# ==========================================

def gerar_parcelas_despesa(despesa):

    # Converter o valor total para centavos
    total_centavos = int(
        despesa.valor_total * Decimal('100')
    )

    quantidade = despesa.quantidade_parcelas

    # Dividir os valores sem perder centavos
    valor_base, resto = divmod(
        total_centavos,
        quantidade
    )

    data_compra = despesa.data_compra

    parcelas = []

    for i in range(quantidade):

        valor_centavos = (
            valor_base + (1 if i < resto else 0)
        )

        valor_parcela = (
            Decimal(valor_centavos) / Decimal('100')
        )

        # Calcular mês e ano
        indice_mes = (
            data_compra.year * 12
            + data_compra.month - 1
            + i
        )

        ano, mes_zero = divmod(indice_mes, 12)

        mes = mes_zero + 1

        # Corrigir datas como 31 de janeiro
        ultimo_dia = calendar.monthrange(
            ano,
            mes
        )[1]

        dia = min(
            data_compra.day,
            ultimo_dia
        )

        data_vencimento = date(
            ano,
            mes,
            dia
        )

        parcelas.append(
            Parcela(
                despesa=despesa,
                numero=i + 1,
                valor=valor_parcela,
                data_vencimento=data_vencimento
            )
        )

    Parcela.objects.bulk_create(parcelas)


# ==========================================
# EDITAR DESPESA
# ==========================================

@login_required
def editar_despesa(request, despesa_id):

    despesa = get_object_or_404(
        Despesa,
        id=despesa_id,
        usuario=request.user
    )

    mes_retorno = request.GET.get('mes', '')

    if request.method == 'POST':

        mes_retorno = request.POST.get('mes_retorno', '')

        form = DespesaForm(
            request.POST,
            instance=despesa,
            usuario=request.user
        )

        if form.is_valid():

            with transaction.atomic():

                # Atualizar os dados da compra
                despesa = form.save(commit=False)
                despesa.usuario = request.user
                despesa.save()

                # Apagar as parcelas antigas
                despesa.parcelas.all().delete()

                # Gerar novamente todas as parcelas
                gerar_parcelas_despesa(despesa)

            messages.success(
                request,
                f'Despesa "{despesa.descricao}" '
                'atualizada com sucesso! '
                'As parcelas foram recalculadas.'
            )

            return redirect(
                url_projecoes_retorno(mes_retorno)
            )

    else:

        form = DespesaForm(
            instance=despesa,
            usuario=request.user
        )

    return render(
        request,
        'principal/editar_despesa.html',
        {
            'form': form,
            'despesa': despesa,
            'mes_retorno': mes_retorno
        }
    )


# ==========================================
# URL DE RETORNO DAS PROJEÇÕES
# ==========================================

def url_projecoes_retorno(mes):

    if re.fullmatch(
        r'\d{4}-(0[1-9]|1[0-2])',
        mes or ''
    ):

        return f"{reverse('projecoes')}?mes={mes}"

    return reverse('projecoes')


# ==========================================
# EXCLUIR DESPESA E TODAS AS SUAS PARCELAS
# ==========================================

@login_required
@require_POST
def excluir_despesa(request, despesa_id):

    despesa = get_object_or_404(
        Despesa,
        id=despesa_id,
        usuario=request.user
    )

    descricao = despesa.descricao

    quantidade_parcelas = despesa.parcelas.count()

    mes_retorno = request.POST.get(
        'mes_retorno',
        ''
    )

    with transaction.atomic():

        # Excluir a compra
        despesa.delete()

    messages.success(
        request,
        f'Despesa "{descricao}" excluída com sucesso! '
        f'{quantidade_parcelas} parcela(s) removida(s).'
    )

    return redirect(
        url_projecoes_retorno(mes_retorno)
    )



