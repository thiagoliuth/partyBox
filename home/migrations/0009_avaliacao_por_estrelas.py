from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


def converter_avaliacoes(apps, schema_editor):
    interacoes = apps.get_model("home", "InteracaoEvento").objects.using(schema_editor.connection.alias)
    eventos = apps.get_model("home", "Evento").objects.using(schema_editor.connection.alias)

    interacoes.filter(interaction_type="like").update(meias_estrelas=10)
    interacoes.filter(interaction_type="dislike").update(meias_estrelas=1)
    eventos.update(mediaClassificacao=0)
    resumo = interacoes.order_by().values("evento_id").annotate(
        total=models.Count("pk"), media=models.Avg("meias_estrelas")
    )
    for votos in resumo.iterator():
        eventos.filter(pk=votos["evento_id"]).update(
            totalVotos=votos["total"], mediaClassificacao=votos["media"] / 2
        )


class Migration(migrations.Migration):
    dependencies = [("home", "0008_alter_categoria_tipo")]

    operations = [
        migrations.AddField(
            model_name="interacaoevento",
            name="meias_estrelas",
            field=models.PositiveSmallIntegerField(null=True, verbose_name="Meias estrelas"),
        ),
        migrations.AddField(
            model_name="evento",
            name="totalVotos",
            field=models.PositiveIntegerField(default=0),
        ),
        # A downgrade would lose every intermediate star rating.
        migrations.RunPython(converter_avaliacoes),
        migrations.AlterField(
            model_name="interacaoevento",
            name="meias_estrelas",
            field=models.PositiveSmallIntegerField(
                validators=[MinValueValidator(1), MaxValueValidator(10)],
                verbose_name="Meias estrelas",
            ),
        ),
        migrations.AddConstraint(
            model_name="interacaoevento",
            constraint=models.CheckConstraint(
                condition=models.Q(meias_estrelas__in=range(1, 11)),
                name="interacao_evento_nota_valida",
            ),
        ),
        migrations.RemoveField(model_name="interacaoevento", name="interaction_type"),
        migrations.RemoveField(model_name="evento", name="votosPositivos"),
        migrations.RemoveField(model_name="evento", name="votosNegativos"),
    ]
