"""Explicitly requested real sites, through existing API views; atomic and repeatable."""
import json
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework.test import APIRequestFactory, force_authenticate
from core.admin_views import CampusCreate, SiteCreate
from core.models import Campus, Site, Service, Institution
actor=get_user_model().objects.get(username='gibarra@modelo.edu.mx',is_active=True,is_superuser=True)
factory=APIRequestFactory()
def post(view,data):
    request=factory.post('/',data,format='json',HTTP_HOST='plansaludmodelo.online',secure=True)
    force_authenticate(request,user=actor)
    response=view.as_view()(request)
    assert response.status_code==201, str(response.data)
    return response.data['id']
with transaction.atomic():
    institution=Institution.objects.select_for_update().get(pk=1)
    services=list(Service.objects.order_by('pk').values())
    casita=Site.objects.get(pk=3).__dict__.copy();casita.pop('_state')
    result=[]
    for name,tz in [('Universidad Modelo Campus Merida','America/Merida'),('Universidad Modelo Campus Valladolid','America/Merida'),('Universidad Modelo Campus Chetumal','America/Cancun'),('Plantel Escuela Modelo','America/Merida')]:
        campus=Campus.objects.filter(institution=institution,name=name).first()
        campus_id=campus.pk if campus else post(CampusCreate,{'institution':institution.pk,'name':name})
        site=Site.objects.filter(campus_id=campus_id,name=name).first()
        site_id=site.pk if site else post(SiteCreate,{'campus':campus_id,'name':name,'timezone':tz})
        result.append({'id':site_id,'name':name,'created':site is None})
    assert services==list(Service.objects.order_by('pk').values())
    after=Site.objects.get(pk=3).__dict__.copy();after.pop('_state');assert after==casita
print(json.dumps({'sites':result,'services_and_casita_unchanged':True},ensure_ascii=False))
