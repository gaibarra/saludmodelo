from rest_framework import serializers

from .admin_serializers import StrictSerializer

NOTE_KINDS = ('assessment', 'evolution', 'reassessment', 'home_program', 'referral', 'closure', 'amendment')
PURPOSES = ('rules', 'privacy', 'treatment', 'media', 'teaching', 'research', 'publication')


class OpenEpisode(StrictSerializer):
    session = serializers.UUIDField(required=False)
    person = serializers.IntegerField(min_value=1, required=False)
    policy = serializers.IntegerField(min_value=1, required=False)
    source = serializers.ChoiceField(choices=['digital', 'paper'], default='digital')
    request_key = serializers.UUIDField()

    def validate(self, data):
        direct = 'person' in data and 'policy' in data
        if 'session' in data and (direct or data['source'] == 'paper'):
            raise serializers.ValidationError('Seleccione una cita o una ficha de Archivo.')
        if 'session' not in data and (not direct or data['source'] != 'paper'):
            raise serializers.ValidationError('Seleccione una cita o el paciente y sede para Archivo.')
        return data


class Identity(StrictSerializer):
    birth_date = serializers.DateField(required=False)
    age = serializers.IntegerField(min_value=0, max_value=130, required=False)
    sex = serializers.CharField(max_length=40)
    address = serializers.CharField(max_length=500)
    informant = serializers.CharField(max_length=200)
    representative = serializers.CharField(max_length=200, allow_blank=True, default='')
    representation_evidence = serializers.CharField(max_length=500, allow_blank=True, default='')
    accommodations = serializers.CharField(max_length=400, allow_blank=True, default='')

    def validate(self, data):
        if not ('birth_date' in data or 'age' in data):
            raise serializers.ValidationError('Indique fecha de nacimiento o edad comprobada.')
        return data


class Intake(StrictSerializer):
    complaint = serializers.CharField(max_length=1000)
    functional_goal = serializers.CharField(max_length=500, allow_blank=True, default='')
    onset = serializers.CharField(max_length=500, allow_blank=True, default='')
    family_history = serializers.CharField(max_length=1500, allow_blank=True, default='')
    medical_history = serializers.CharField(max_length=1500, allow_blank=True, default='')
    habits = serializers.CharField(max_length=1500, allow_blank=True, default='')
    treatments = serializers.CharField(max_length=1500, allow_blank=True, default='')
    medications = serializers.CharField(max_length=1000, allow_blank=True, default='')
    allergies = serializers.CharField(max_length=1000, allow_blank=True, default='')
    systems = serializers.CharField(max_length=1500, allow_blank=True, default='')
    diagnostic_source = serializers.CharField(max_length=1000, allow_blank=True, default='')
    pain = serializers.ChoiceField(choices=['yes', 'no', 'unknown'], default='unknown')
    pain_details = serializers.CharField(max_length=1500, allow_blank=True, default='')
    swelling = serializers.ChoiceField(choices=['yes', 'no', 'unknown'], default='unknown')
    swelling_details = serializers.CharField(max_length=1500, allow_blank=True, default='')
    screening = serializers.ChoiceField(choices=['pending', 'continue', 'defer', 'refer'], default='pending')
    screening_note = serializers.CharField(max_length=1000, allow_blank=True, default='')
    other_reported_services = serializers.CharField(max_length=600, allow_blank=True, default='')
    socioeconomic = serializers.DictField(child=serializers.CharField(max_length=400, allow_blank=True), required=False)

    def validate(self, data):
        if data['pain'] != 'yes':
            data['pain_details'] = ''
        if data['swelling'] != 'yes':
            data['swelling_details'] = ''
        if data['screening'] in {'defer', 'refer'} and not data['screening_note']:
            raise serializers.ValidationError('Registre la decisión y su motivo.')
        if len(data.get('socioeconomic', {})) > 16 or any(len(k) > 60 for k in data.get('socioeconomic', {})):
            raise serializers.ValidationError('Estudio socioeconómico fuera del formato.')
        return data


class EpisodeUpdate(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)
    identity = Identity(required=False)
    identity_revision = serializers.IntegerField(min_value=1, required=False)
    intake = Intake(required=False)


class AuthorizationInput(StrictSerializer):
    purpose = serializers.ChoiceField(choices=PURPOSES)
    decision = serializers.ChoiceField(choices=['accepted', 'declined', 'revoked'])
    document_version = serializers.CharField(max_length=40)
    signed_by = serializers.CharField(max_length=200)
    capacity = serializers.ChoiceField(choices=['patient', 'representative'])
    evidence = serializers.CharField(max_length=500)
    revision = serializers.IntegerField(min_value=1)


class Measurement(StrictSerializer):
    scale = serializers.CharField(max_length=100)
    version = serializers.CharField(max_length=35)
    unit = serializers.CharField(max_length=30)
    value = serializers.CharField(max_length=60)
    location = serializers.CharField(max_length=80, allow_blank=True, default='')


class NoteData(StrictSerializer):
    subjective = serializers.CharField(max_length=4000, allow_blank=True, default='')
    objective = serializers.CharField(max_length=4000, allow_blank=True, default='')
    analysis = serializers.CharField(max_length=4000, allow_blank=True, default='')
    plan = serializers.CharField(max_length=4000, allow_blank=True, default='')
    prognosis = serializers.CharField(max_length=1000, allow_blank=True, default='')
    intervention = serializers.CharField(max_length=3000, allow_blank=True, default='')
    safety = serializers.CharField(max_length=1000, allow_blank=True, default='')
    goals = serializers.CharField(max_length=1500, allow_blank=True, default='')
    phase = serializers.CharField(max_length=100, allow_blank=True, default='')
    frequency = serializers.CharField(max_length=200, allow_blank=True, default='')
    session_count = serializers.IntegerField(min_value=1, max_value=1000, required=False)
    session_duration = serializers.IntegerField(min_value=1, max_value=480, required=False)
    progression = serializers.CharField(max_length=1500, allow_blank=True, default='')
    protocol = serializers.CharField(max_length=1000, allow_blank=True, default='')
    destination = serializers.CharField(max_length=400, allow_blank=True, default='')
    outcome = serializers.ChoiceField(choices=['discharged','abandoned','administrative','suspended','declined','referred'], required=False)
    measurements = Measurement(many=True, required=False, max_length=60)


class NoteInput(StrictSerializer):
    kind = serializers.ChoiceField(choices=NOTE_KINDS)
    session = serializers.UUIDField(required=False)
    amendment_of = serializers.UUIDField(required=False)
    care_at = serializers.DateTimeField()
    data = NoteData()
    request_key = serializers.UUIDField()


class NotePatch(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)
    data = NoteData()


class ClinicalNoteReviewInput(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)
    action = serializers.ChoiceField(choices=['submit', 'return', 'sign'])
    message = serializers.CharField(max_length=500, allow_blank=True, default='')
    paper_code = serializers.RegexField(r'^[A-Fa-f0-9]{12}$', required=False)
    paper_reference = serializers.CharField(max_length=400, required=False)
    paper_signed_on = serializers.DateField(required=False)
    paper_compared = serializers.BooleanField(required=False)


class ClinicalAssignmentInput(StrictSerializer):
    grant = serializers.IntegerField(min_value=1)
    action = serializers.ChoiceField(choices=['assign', 'revoke'])


class AppointmentLink(StrictSerializer):
    session = serializers.UUIDField()


class LegacyInput(StrictSerializer):
    legacy_folio = serializers.CharField(max_length=120)
    series = serializers.CharField(max_length=100)
    location = serializers.CharField(max_length=200)
    volume = serializers.CharField(max_length=50)
    expected_pages = serializers.IntegerField(min_value=1, max_value=1000)
    first_care = serializers.DateField(required=False)
    last_care = serializers.DateField(required=False)
    active_case = serializers.BooleanField(default=False)
    batch = serializers.CharField(max_length=120, allow_blank=True, default='')


class LegacyIndexEntry(StrictSerializer):
    kind = serializers.CharField(max_length=80)
    first_page = serializers.IntegerField(min_value=1)
    last_page = serializers.IntegerField(min_value=1)
    block = serializers.ChoiceField(choices=['whole','upper','lower'], default='whole')
    act_date = serializers.DateField(required=False)
    original_author = serializers.CharField(max_length=150, allow_blank=True, default='')
    signature = serializers.ChoiceField(choices=['visible','absent','illegible','not_applicable'])


class FileStart(StrictSerializer):
    request_key = serializers.UUIDField()
    category = serializers.ChoiceField(choices=['photo','video','paper'])
    name = serializers.CharField(max_length=200)
    description = serializers.CharField(max_length=500)
    size = serializers.IntegerField(min_value=1, max_value=100_000_000)
    note = serializers.UUIDField(required=False)
    legacy = LegacyInput(required=False)


class FileReview(StrictSerializer):
    action = serializers.ChoiceField(choices=['approve','return'])
    message = serializers.CharField(max_length=500, allow_blank=True, default='')
    index = LegacyIndexEntry(many=True, min_length=1, max_length=300, required=False)


class CoordinationWindow(StrictSerializer):
    starts = serializers.DateTimeField()
    ends = serializers.DateTimeField()


class SuggestionsInput(StrictSerializer):
    resources = serializers.ListField(child=serializers.IntegerField(min_value=1), min_length=1, max_length=20)
    starting_on = serializers.DateField()
    duration = serializers.IntegerField(min_value=15, max_value=180)
    same_day_requested = serializers.BooleanField(default=False)
    after = serializers.UUIDField(required=False)
    before = serializers.UUIDField(required=False)
    replacing = serializers.UUIDField(required=False)


class ManagedProofInput(StrictSerializer):
    device = serializers.UUIDField()


class LegacyContinuityInput(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)
    document = serializers.UUIDField()
    page = serializers.IntegerField(min_value=1)
    assessment = serializers.CharField(max_length=1500)
    precautions = serializers.CharField(max_length=1500)
    plan = serializers.CharField(max_length=1500)
    progress = serializers.CharField(max_length=1500)
    scope = serializers.CharField(max_length=1000)
    measurements = Measurement(many=True, required=False, max_length=60)


class AdministrativeReviewInput(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)
    restore = serializers.BooleanField()
    reason = serializers.CharField(max_length=500)
