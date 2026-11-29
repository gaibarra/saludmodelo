from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('core', '0051_site_archive')]
    operations = [migrations.AlterField(model_name='roleassignment',name='role',field=models.CharField(max_length=30,choices=[(r,r) for r in ['director','coordinator','manager','contributor','compliance','clinical','developer','technical','auditor','scheduler','health_coordinator','health_advisor','health_intern','health_trainee']]))]
