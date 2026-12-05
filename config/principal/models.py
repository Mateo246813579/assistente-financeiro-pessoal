
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


# 1. Categorias de despesas
class Categoria(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='categorias'
    )

    nome = models.CharField(max_length=100)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['usuario', 'nome'],
                name='categoria_unica_por_usuario'
            )
        ]

    def __str__(self):
        return self.nome


# 2. Renda mensal variável
class RendaMensal(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='rendas'
    )

    ano = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )

    valor = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['usuario', 'ano', 'mes'],
                name='renda_unica_por_mes'
            )
        ]
        ordering = ['-ano', '-mes']

    def __str__(self):
        return f'{self.mes}/{self.ano} - R$ {self.valor}'


# 3. Despesas
class Despesa(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='despesas'
    )

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name='despesas'
    )

    descricao = models.CharField(max_length=200)

    valor_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    data_compra = models.DateField()

    quantidade_parcelas = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-data_compra']

    def __str__(self):
        return self.descricao


# 4. Parcelas das despesas
class Parcela(models.Model):
    despesa = models.ForeignKey(
        Despesa,
        on_delete=models.CASCADE,
        related_name='parcelas'
    )

    numero = models.PositiveSmallIntegerField()

    valor = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    data_vencimento = models.DateField()

    class Meta:
        ordering = ['data_vencimento', 'numero']
        constraints = [
            models.UniqueConstraint(
                fields=['despesa', 'numero'],
                name='parcela_unica_por_despesa'
            )
        ]

    def __str__(self):
        return f'Parcela {self.numero} - R$ {self.valor}'
