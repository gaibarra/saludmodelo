"""Private clinical records. None of these models are exposed by the generic admin API."""
import uuid

from django.conf import settings
from django.db import models
from django.db.models import F, Q

user_model = settings.AUTH_USER_MODEL
protect = models.PROTECT


class ClinicalEstablishment(models.Model):
    school = models.ForeignKey('core.School', on_delete=protect)
    code = models.SlugField()
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=400)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['school', 'code'], name='clinical_establishment_code')]


class ClinicalPolicy(models.Model):
    establishment = models.ForeignKey(ClinicalEstablishment, on_delete=protect)
    service = models.ForeignKey('core.Service', on_delete=protect)
    site = models.ForeignKey('core.Site', on_delete=protect)
    specialty = models.CharField(max_length=20, choices=[('physiotherapy', 'Fisioterapia'), ('readaptation', 'Readaptación Deportiva'), ('coordination', 'Sólo coordinación de agenda')])
    version = models.CharField(max_length=40)
    documents = models.JSONField(default=dict)
    rules = models.JSONField(default=dict)
    approved_by = models.ForeignKey(user_model, on_delete=protect, related_name='+')
    approved_at = models.DateTimeField()
    enabled = models.BooleanField(default=False)
    coordination = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['service', 'site', 'version'], name='clinical_policy_version'),
            models.UniqueConstraint(fields=['service', 'site'], condition=Q(enabled=True), name='clinical_one_enabled_policy'),
        ]


class ClinicalGrant(models.Model):
    policy = models.ForeignKey(ClinicalPolicy, on_delete=protect)
    user = models.ForeignKey(user_model, on_delete=protect)
    role = models.CharField(max_length=16, choices=[(x, x) for x in ['professional', 'trainee', 'coordinator', 'archive', 'reviewer']])
    starts = models.DateField()
    ends = models.DateField()
    approved_by = models.ForeignKey(user_model, on_delete=protect, related_name='+')
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(starts__lte=F('ends')), name='clinical_grant_dates'),
            models.CheckConstraint(condition=~Q(user=F('approved_by')), name='clinical_grant_distinct_approver'),
        ]


class ClinicalRecord(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    establishment = models.ForeignKey(ClinicalEstablishment, on_delete=protect)
    person = models.ForeignKey('core.CalendarPerson', on_delete=protect)
    identity = models.JSONField(default=dict)
    identity_revision = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    last_care_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['establishment', 'person'], name='clinical_record_by_person')]


class ClinicalEpisode(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    record = models.ForeignKey(ClinicalRecord, on_delete=protect, related_name='episodes')
    policy = models.ForeignKey(ClinicalPolicy, on_delete=protect)
    opened_by = models.ForeignKey(user_model, on_delete=protect, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='draft')
    source = models.CharField(max_length=10, default='digital')
    intake = models.JSONField(default=dict)
    revision = models.PositiveIntegerField(default=1)
    request_key = models.UUIDField()
    initial_session = models.OneToOneField('core.CalendarSession', null=True, blank=True, on_delete=protect, related_name='clinical_initial_episode')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['opened_by', 'request_key'], name='clinical_episode_retry'),
            models.UniqueConstraint(fields=['record', 'policy'], condition=Q(status__in=['draft', 'active']), name='clinical_one_open_episode_policy'),
        ]


class ClinicalAssignment(models.Model):
    episode = models.ForeignKey(ClinicalEpisode, on_delete=protect, related_name='assignments')
    grant = models.ForeignKey(ClinicalGrant, on_delete=protect)
    supervisor = models.ForeignKey(ClinicalGrant, null=True, blank=True, on_delete=protect, related_name='+')
    assigned_by = models.ForeignKey(user_model, on_delete=protect, related_name='+')
    assigned_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['episode', 'grant'], condition=Q(revoked_at__isnull=True), name='clinical_episode_active_assignment')]


class ClinicalNote(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    episode = models.ForeignKey(ClinicalEpisode, on_delete=protect, related_name='notes')
    author = models.ForeignKey(user_model, on_delete=protect, related_name='+')
    signer = models.ForeignKey(user_model, null=True, blank=True, on_delete=protect, related_name='+')
    session = models.ForeignKey('core.CalendarSession', null=True, blank=True, on_delete=protect, related_name='clinical_notes')
    amendment_of = models.ForeignKey('self', null=True, blank=True, on_delete=protect)
    kind = models.CharField(max_length=20)
    status = models.CharField(max_length=12, default='draft')
    data = models.JSONField(default=dict)
    snapshot = models.JSONField(default=dict)
    care_at = models.DateTimeField()
    signed_at = models.DateTimeField(null=True, blank=True)
    signed_digest = models.CharField(max_length=64, blank=True)
    review_message = models.CharField(max_length=500, blank=True)
    revision = models.PositiveIntegerField(default=1)
    request_key = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['episode', 'author', 'request_key'], name='clinical_note_retry'),
            models.UniqueConstraint(fields=['episode', 'session'], condition=Q(kind='evolution', session__isnull=False), name='clinical_evolution_per_session'),
        ]


class ClinicalAuthorization(models.Model):
    episode = models.ForeignKey(ClinicalEpisode, on_delete=protect, related_name='authorizations')
    purpose = models.CharField(max_length=20)
    decision = models.CharField(max_length=10)
    document_version = models.CharField(max_length=40)
    document_text = models.TextField()
    signed_by = models.CharField(max_length=200)
    capacity = models.CharField(max_length=20)
    evidence = models.CharField(max_length=500)
    actor = models.ForeignKey(user_model, on_delete=protect, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    replaces = models.OneToOneField('self', null=True, blank=True, on_delete=protect, related_name='replacement')


class ClinicalAttendance(models.Model):
    episode = models.ForeignKey(ClinicalEpisode, on_delete=protect, related_name='attendance')
    session = models.OneToOneField('core.CalendarSession', on_delete=protect)
    created_at = models.DateTimeField(auto_now_add=True)


class ClinicalFile(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    episode = models.ForeignKey(ClinicalEpisode, on_delete=protect, related_name='files')
    note = models.ForeignKey(ClinicalNote, null=True, blank=True, on_delete=protect, related_name='files')
    authorization = models.ForeignKey(ClinicalAuthorization, null=True, blank=True, on_delete=protect)
    uploader = models.ForeignKey(user_model, on_delete=protect, related_name='+')
    reviewer = models.ForeignKey(user_model, null=True, blank=True, on_delete=protect, related_name='+')
    category = models.CharField(max_length=10)
    format = models.CharField(max_length=8)
    name = models.CharField(max_length=200)
    description = models.CharField(max_length=500)
    meta = models.JSONField(default=dict)
    expected_bytes = models.PositiveIntegerField()
    received_bytes = models.PositiveIntegerField(default=0)
    digest = models.CharField(max_length=64, blank=True)
    pages = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=18, default='uploading')
    review_message = models.CharField(max_length=500, blank=True)
    request_key = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['uploader', 'request_key'], name='clinical_file_retry')]
        indexes = [models.Index(fields=['status', 'updated_at'], name='clinical_file_queue')]


class ClinicalAudit(models.Model):
    episode = models.ForeignKey(ClinicalEpisode, on_delete=protect, related_name='audit_events')
    actor = models.ForeignKey(user_model, null=True, on_delete=protect, related_name='+')
    action = models.CharField(max_length=45)
    object_id = models.CharField(max_length=40, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)


class ClinicalDevice(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(user_model, on_delete=protect)
    school = models.ForeignKey('core.School', on_delete=protect)
    external_id = models.CharField(max_length=120)
    platform = models.CharField(max_length=12)
    ownership = models.CharField(max_length=14)
    approved_by = models.ForeignKey(user_model, on_delete=protect, related_name='+')
    approved_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['school', 'external_id'], name='clinical_device_enrollment'),
            models.CheckConstraint(condition=~Q(user=F('approved_by')), name='clinical_device_distinct_approver'),
        ]
