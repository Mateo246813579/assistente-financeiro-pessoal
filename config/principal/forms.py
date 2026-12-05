
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from decimal import Decimal
from django.utils import timezone

from .models import RendaMensal, Categoria, Despesa


Usuario = get_user_model()


# FORMULÁRIO DE CADASTRO DE USUÁRIOS
class CadastroUsuarioForm(UserCreationForm):

    class Meta:
        model = Usuario
        fields = ('username',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['username'].label = 'Nome de usuário'
        self.fields['username'].help_text = (
            'Use letras, números e os caracteres . @ + - _. '
            'Não utilize espaços.'
        )

        self.fields['password1'].label = 'Senha'
        self.fields['password1'].help_text = (
            'Utilize pelo menos 8 caracteres e evite senhas comuns.'
        )

        self.fields['password2'].label = 'Confirme sua senha'
        self.fields['password2'].help_text = (
            'Digite novamente a mesma senha.'
        )

        campos = {
            'username': {
                'class': 'form-control form-control-lg',
                'placeholder': 'Escolha seu nome de usuário',
                'autocomplete': 'username',
                'autocapitalize': 'none',
                'spellcheck': 'false',
            },
            'password1': {
                'class': 'form-control form-control-lg',
                'placeholder': 'Crie uma senha',
                'autocomplete': 'new-password',
            },
            'password2': {
                'class': 'form-control form-control-lg',
                'placeholder': 'Repita sua senha',
                'autocomplete': 'new-password',
            },
        }

        for campo, atributos in campos.items():
            self.fields[campo].widget.attrs.update(atributos)


# FORMULÁRIO DE RENDA MENSAL
class RendaMensalForm(forms.ModelForm):

    class Meta:
        
        model = RendaMensal

        fields = ('mes', 'ano', 'valor')

        labels = {
            'mes': 'Mês',
            'ano': 'Ano',
            'valor': 'Valor da renda (R$)',
        }
        
        widgets = {
            'mes': forms.Select(
                choices=[
                    (1, 'Janeiro'),
                    (2, 'Fevereiro'),
                    (3, 'Março'),
                    (4, 'Abril'),
                    (5, 'Maio'),
                    (6, 'Junho'),
                    (7, 'Julho'),
                    (8, 'Agosto'),
                    (9, 'Setembro'),
                    (10, 'Outubro'),
                    (11, 'Novembro'),
                    (12, 'Dezembro'),
                ],
                attrs={'class': 'form-select'}
            ),

            'ano': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Ex.: 2026',
                    'min': '2020',
                    'max': '2100',
                }
            ),

            'valor': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Ex.: 3000,00',
                    'min': '0',
                    'step': '0.01',
                }
            ),
            
        }


# FORMULÁRIO DE CATEGORIAS
class CategoriaForm(forms.ModelForm):

    class Meta:
        model = Categoria

        fields = ('nome',)

        labels = {
            'nome': 'Nome da categoria',
        }

        widgets = {
            'nome': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Ex.: Alimentação',
                    'maxlength': '100',
                }
            ),
        }

# ==========================================
# FORMULÁRIO DE NOVA DESPESA
# ==========================================

class DespesaForm(forms.ModelForm):

    class Meta:
        model = Despesa

        fields = (
            'descricao',
            'valor_total',
            'categoria',
            'data_compra',
            'quantidade_parcelas'
        )

        labels = {
            'descricao': 'Descrição da despesa',
            'valor_total': 'Valor total (R$)',
            'categoria': 'Categoria',
            'data_compra': 'Data da compra',
            'quantidade_parcelas': 'Quantidade de parcelas',
        }

        help_texts = {
            'valor_total': 'Informe o valor total da compra, não o valor da parcela.',
            'quantidade_parcelas': 'Escolha de 1 a 12 vezes.',
        }

        widgets = {
            'descricao': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Ex.: Compra de notebook',
                    'maxlength': '200',
                }
            ),

            'valor_total': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Ex.: 1200,00',
                    'min': '0.01',
                    'step': '0.01',
                    'inputmode': 'decimal',
                }
            ),

            'categoria': forms.Select(
                attrs={
                    'class': 'form-select',
                }
            ),

            'data_compra': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                }
            ),

            'quantidade_parcelas': forms.Select(
                choices=[
                    (i, f'{i} vez' if i == 1 else f'{i} vezes')
                    for i in range(1, 13)
                ],
                attrs={
                    'class': 'form-select',
                }
            ),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)

        # Mostrar somente categorias do usuário autenticado
        if usuario is not None:
            self.fields['categoria'].queryset = (
                Categoria.objects.filter(
                    usuario=usuario
                ).order_by('nome')
            )
        else:
            self.fields['categoria'].queryset = Categoria.objects.none()

        # Definir data atual como padrão
        self.fields['data_compra'].initial = timezone.localdate()

    def clean(self):
        cleaned_data = super().clean()

        valor_total = cleaned_data.get('valor_total')
        quantidade = cleaned_data.get('quantidade_parcelas')

        if valor_total is not None and quantidade is not None:

            valor_minimo = Decimal(quantidade) * Decimal('0.01')

            if valor_total < valor_minimo:
                self.add_error(
                    'valor_total',
                    'O valor total não é suficiente para distribuir '
                    'todas as parcelas em centavos.'
                )

        return cleaned_data

