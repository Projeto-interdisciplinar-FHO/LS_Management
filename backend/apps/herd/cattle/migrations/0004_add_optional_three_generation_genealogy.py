from django.db import migrations, models


GENEALOGY_FIELDS = (
    'brinco_pai',
    'brinco_mae',
    'brinco_avo_paterno',
    'brinco_avo_paterna',
    'brinco_avo_materno',
    'brinco_avo_materna',
    'brinco_bisavo_pai_avo_paterno',
    'brinco_bisavo_mae_avo_paterno',
    'brinco_bisavo_pai_avo_paterna',
    'brinco_bisavo_mae_avo_paterna',
    'brinco_bisavo_pai_avo_materno',
    'brinco_bisavo_mae_avo_materno',
    'brinco_bisavo_pai_avo_materna',
    'brinco_bisavo_mae_avo_materna',
)


class Migration(migrations.Migration):

    dependencies = [
        ('cattle', '0003_remove_cow_active_cow_score_cow_status'),
    ]

    operations = [
        migrations.AddField(
            model_name=model_name,
            name=field_name,
            field=models.IntegerField(blank=True, null=True),
        )
        for model_name in ('bull', 'cow')
        for field_name in GENEALOGY_FIELDS
    ]
