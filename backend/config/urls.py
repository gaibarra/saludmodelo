from core.passwords import PasswordChange
from core.report_schedules import ReportScheduleHistory
from core.exceptional_mfa import RecoveryRequests,RecoveryReview
from core.tracking.views import AdministrativeTimeRequest,AdministrativeTimeDecision,AdministrativeTimeList
from core.source_changes import SourceChanges,SourceReview
from core.reservations import PlanningControl
from core.task_capacity import TaskCapacity
from django.urls import path,include
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView,SpectacularSwaggerView
from core.views import *
from core.interviews import InterviewView
from core.mfa import MFAView
from core.tracking.views import Board,TaskDetail,TaskChange,BaselineDecision,BaselinePreview,DependencyOptions,TaskHistory,TaskState,TaskTime,TaskTimeCorrection,Calendar,SourceCalendar
from core.compliance import ComplianceOptions,ComplianceList,ComplianceDetail,ComplianceCheck,ComplianceApprove,ComplianceExport
from core.capacity import Institutions,CapacityBoard,CapacityReview
from core.decisions import DecisionList,DecisionDetail
from core.reports import WeeklyReport
from core.report_delivery import ReportDistribution, ReportInbox, ReportAcknowledge
from core.report_schedules import ReportScheduleView, ReportBackfillView
from core.decision_notices import DecisionNoticeAcknowledge
from core.saved_reports import SavedReportList, SavedReportDetail, ReportDispositionView
from core.ai.views import AnswerReleaseView,AnswerReleaseRevokeView,DecisionView,PolicyView,ReleaseView,ReleaseRevokeView,AssistantView,ResultView
from core.document_views import DocumentView,FragmentView,RetryView
from core.consultation_views import ConsultationView
from core.admin_views import SetupView,CampusCreate,SiteCreate,UserCreate,ServiceAdminView,AssignmentView,CatalogView,QuestionnaireView
r=DefaultRouter();r.register('services',ServiceView,basename='service');r.register('answers',AnswerView,basename='answer');r.register('tasks',TaskView,basename='task')
r.register('administration/services',ServiceAdminView,basename='admin-service')
r.register('administration/assignments',AssignmentView,basename='assignment')
r.register('questionnaires',QuestionnaireView,basename='questionnaire')
r.register('consultations',ConsultationView,basename='consultation')
urlpatterns=[path('api/v1/security/password/',PasswordChange.as_view()),path('api/v1/reports/services/<int:service>/schedule/runs/',ReportScheduleHistory.as_view()),path('api/v1/security/recoveries/',RecoveryRequests.as_view()),path('api/v1/security/recoveries/<int:pk>/review/',RecoveryReview.as_view()),path('api/v1/tracking/time/<int:pk>/administrative/',AdministrativeTimeRequest.as_view()),path('api/v1/tracking/time-requests/<int:pk>/decision/',AdministrativeTimeDecision.as_view()),path('api/v1/tracking/tasks/<int:pk>/time-requests/',AdministrativeTimeList.as_view()),path('api/v1/questionnaires/<int:pk>/source-changes/',SourceChanges.as_view()),path('api/v1/source-changes/<int:pk>/review/',SourceReview.as_view()),path('api/v1/tracking/tasks/<int:pk>/history/',TaskHistory.as_view()),path('api/v1/tracking/services/<int:service>/dependencies/',DependencyOptions.as_view()),path('api/v1/tracking/changes/<int:pk>/preview/',BaselinePreview.as_view()),path('api/v1/capacity/institutions/<int:institution>/planning/',PlanningControl.as_view()),path('api/v1/tracking/services/<int:service>/capacity/',TaskCapacity.as_view()),path('api/v1/tracking/time/<int:pk>/correct/',TaskTimeCorrection.as_view()),path('api/v1/reports/inbox/',ReportInbox.as_view()),path('api/v1/reports/deliveries/<int:pk>/acknowledge/',ReportAcknowledge.as_view()),path('api/v1/reports/saved/<int:pk>/distribution/',ReportDistribution.as_view()),path('api/v1/reports/services/<int:service>/backfill/',ReportBackfillView.as_view()),path('api/v1/reports/services/<int:service>/schedule/',ReportScheduleView.as_view()),path('api/v1/decisions/<int:pk>/acknowledge/',DecisionNoticeAcknowledge.as_view()),path('api/v1/reports/saved/<int:pk>/disposition/',ReportDispositionView.as_view()),path('api/v1/reports/services/<int:service>/saved/',SavedReportList.as_view()),path('api/v1/reports/saved/<int:pk>/',SavedReportDetail.as_view()),path('api/v1/capacity/institutions/',Institutions.as_view()),path('api/v1/capacity/institutions/<int:institution>/',CapacityBoard.as_view()),path('api/v1/capacity/changes/<int:pk>/review/',CapacityReview.as_view()),path('api/v1/decisions/services/<int:service>/',DecisionList.as_view()),path('api/v1/decisions/<int:pk>/',DecisionDetail.as_view()),path('api/v1/reports/services/<int:service>/weekly/',WeeklyReport.as_view()),path('api/v1/reports/services/<int:service>/weekly/export/',WeeklyReport.as_view(),{'export':True}),path('api/v1/ai/answer-releases/<int:instance>/',AnswerReleaseView.as_view()),path('api/v1/ai/answer-releases/<int:pk>/revoke/',AnswerReleaseRevokeView.as_view()),path('api/v1/interviews/<int:instance>/',InterviewView.as_view()),path('api/v1/mfa/',MFAView.as_view()),path('api/v1/tracking/services/<int:service>/',Board.as_view()),path('api/v1/tracking/services/<int:service>/calendar/',Calendar.as_view()),path('api/v1/tracking/services/<int:service>/source/',SourceCalendar.as_view()),path('api/v1/tracking/tasks/<int:pk>/',TaskDetail.as_view()),path('api/v1/tracking/tasks/<int:pk>/change/',TaskChange.as_view()),path('api/v1/tracking/tasks/<int:pk>/state/',TaskState.as_view()),path('api/v1/tracking/tasks/<int:pk>/time/',TaskTime.as_view()),path('api/v1/tracking/changes/<int:pk>/decision/',BaselineDecision.as_view()),path('api/v1/compliance/services/<int:service>/options/',ComplianceOptions.as_view()),path('api/v1/compliance/services/<int:service>/export/',ComplianceExport.as_view()),path('api/v1/compliance/services/<int:service>/',ComplianceList.as_view()),path('api/v1/compliance/records/<int:pk>/',ComplianceDetail.as_view()),path('api/v1/compliance/records/<int:pk>/test/',ComplianceCheck.as_view()),path('api/v1/compliance/records/<int:pk>/review/',ComplianceApprove.as_view()),path('api/v1/ai/requests/<int:pk>/decision/',DecisionView.as_view()),path('api/v1/ai/policies/<int:service>/',PolicyView.as_view()),path('api/v1/ai/releases/<int:instance>/',ReleaseView.as_view()),path('api/v1/ai/releases/<int:pk>/revoke/',ReleaseRevokeView.as_view()),path('api/v1/ai/questions/<int:instance>/',AssistantView.as_view()),path('api/v1/ai/requests/<int:pk>/',ResultView.as_view()),path('api/v1/evidence/<uuid:pk>/retry/',RetryView.as_view()),path('api/v1/evidence/<uuid:pk>/',DocumentView.as_view()),path('api/v1/evidence/<uuid:pk>/fragments/',FragmentView.as_view()),path('api/v1/administration/setup/',SetupView.as_view()),path('api/v1/administration/campuses/',CampusCreate.as_view()),path('api/v1/administration/sites/',SiteCreate.as_view()),path('api/v1/administration/users/',UserCreate.as_view()),path('api/v1/administration/catalog/',CatalogView.as_view()),path('api/v1/session/',SessionView.as_view()),path('api/v1/dashboard/',DashboardView.as_view()),path('api/v1/evidence/<uuid:pk>/download/',DownloadView.as_view()),path('api/v1/',include(r.urls)),path('api/v1/schema/',SpectacularAPIView.as_view(),name='schema'),path('api/v1/docs/',SpectacularSwaggerView.as_view(url_name='schema'))]

from core.public_portal import PublicServices,PatientRegister,PatientSession
from core.patient_password_reset_views import PatientResetConfirm, PatientResetRequest
from core.agenda import PatientRequests as PatientAppointments,PatientAction as PatientAppointmentDetail,StaffRequests as StaffAppointments,StaffAction as StaffAppointmentDecision,AgendaConfiguration,LegacyWithdraw
urlpatterns += [
    path('api/v1/agenda/schools/<int:pk>/',AgendaConfiguration.as_view()),
    path('api/v1/public/appointments/<uuid:public_id>/actions/',PatientAppointmentDetail.as_view()),
    path('api/v1/public/services/',PublicServices.as_view()),
    path('api/v1/public/register/',PatientRegister.as_view()),
    path('api/v1/public/session/',PatientSession.as_view()),
    path('api/v1/public/password-reset/request/',PatientResetRequest.as_view()),
    path('api/v1/public/password-reset/confirm/',PatientResetConfirm.as_view()),
    path('api/v1/public/appointments/',PatientAppointments.as_view()),
    path('api/v1/public/appointments/<uuid:public_id>/withdraw/',LegacyWithdraw.as_view()),
    path('api/v1/staff/appointments/',StaffAppointments.as_view()),
    path('api/v1/staff/appointments/<uuid:public_id>/decision/',StaffAppointmentDecision.as_view()),
]

from core.academic import AcademicOptions,AcademicCycles,AcademicStudents,AcademicPlacements,AcademicPlacementRevoke,AcademicPractices,AcademicResubmit,AcademicReview,AcademicHistory,AcademicSummary
urlpatterns += [
    path('api/v1/academic/options/',AcademicOptions.as_view()),
    path('api/v1/academic/cycles/',AcademicCycles.as_view()),
    path('api/v1/academic/students/',AcademicStudents.as_view()),
    path('api/v1/academic/placements/',AcademicPlacements.as_view()),
    path('api/v1/academic/placements/<int:pk>/revoke/',AcademicPlacementRevoke.as_view()),
    path('api/v1/academic/practices/',AcademicPractices.as_view()),
    path('api/v1/academic/practices/<int:pk>/resubmit/',AcademicResubmit.as_view()),
    path('api/v1/academic/practices/<int:pk>/review/',AcademicReview.as_view()),
    path('api/v1/academic/practices/<int:pk>/history/',AcademicHistory.as_view()),
    path('api/v1/academic/summary/',AcademicSummary.as_view()),
]

from core.academic_assessment import AcademicRubrics,AcademicEvaluations,AcademicEvaluationHistory,AcademicReports,AcademicReportDetail,AcademicReportClose,AcademicCycleReopen
urlpatterns += [
    path('api/v1/academic/rubrics/',AcademicRubrics.as_view()),
    path('api/v1/academic/placements/<int:placement>/evaluations/',AcademicEvaluations.as_view()),
    path('api/v1/academic/placements/<int:placement>/evaluations/history/',AcademicEvaluationHistory.as_view()),
    path('api/v1/academic/cycles/<int:cycle>/reports/',AcademicReports.as_view()),
    path('api/v1/academic/reports/<int:pk>/',AcademicReportDetail.as_view()),
    path('api/v1/academic/reports/<int:pk>/close/',AcademicReportClose.as_view()),
    path('api/v1/academic/cycles/<int:cycle>/reopen/',AcademicCycleReopen.as_view()),
]

from core.school_views import Schools,SchoolDashboard,SchoolManagement,SchoolUserCreate,SchoolServiceCreate,SchoolGrants,SchoolGrantRevoke
urlpatterns += [
    path('api/v1/schools/',Schools.as_view()),
    path('api/v1/schools/<int:pk>/',SchoolDashboard.as_view()),
    path('api/v1/schools/<int:pk>/management/',SchoolManagement.as_view()),
    path('api/v1/schools/<int:pk>/users/',SchoolUserCreate.as_view()),
    path('api/v1/schools/<int:pk>/services/',SchoolServiceCreate.as_view()),
    path('api/v1/schools/<int:pk>/academic-grants/',SchoolGrants.as_view()),
    path('api/v1/schools/<int:pk>/academic-grants/<int:grant>/revoke/',SchoolGrantRevoke.as_view()),
]

from core.school_users import SchoolAccounts,SchoolAccountDetail,SchoolAccountReactivate
urlpatterns += [
    path('api/v1/schools/<int:pk>/accounts/',SchoolAccounts.as_view()),
    path('api/v1/schools/<int:pk>/accounts/<int:user>/',SchoolAccountDetail.as_view()),
    path('api/v1/schools/<int:pk>/accounts/<int:user>/reactivate/',SchoolAccountReactivate.as_view()),
]

from core.cash import CashServices,CashCandidates,CashShifts,CashDetail,CashMovements,CashSummary
urlpatterns += [
    path('api/v1/cash/services/',CashServices.as_view()),
    path('api/v1/cash/services/<int:pk>/responsibles/',CashCandidates.as_view()),
    path('api/v1/cash/shifts/',CashShifts.as_view()),
    path('api/v1/cash/shifts/<int:pk>/',CashDetail.as_view()),
    path('api/v1/cash/shifts/<int:pk>/movements/',CashMovements.as_view()),
    path('api/v1/cash/summary/',CashSummary.as_view()),
]

from core.school_users import SchoolAccountName
urlpatterns += [path("api/v1/schools/<int:pk>/accounts/<int:user>/name/",SchoolAccountName.as_view())]

from core.portal_account import PatientContact,PatientDetail
urlpatterns += [path("api/v1/public/profile/",PatientContact.as_view()),path("api/v1/public/appointments/<uuid:public_id>/",PatientDetail.as_view())]

from core.student_workspace import WorkspaceContext,StudentOverview,StudentPractices,StudentReports
urlpatterns += [
    path('api/v1/academic/workspace/',WorkspaceContext.as_view()),
    path('api/v1/academic/me/',StudentOverview.as_view()),
    path('api/v1/academic/me/practices/',StudentPractices.as_view()),
    path('api/v1/academic/me/reports/',StudentReports.as_view()),
]

from core.staff_workspace import StaffWorkspace
urlpatterns += [path("api/v1/staff/workspace/",StaffWorkspace.as_view())]

from core.calendar_api import CalendarFeed,People,Bookings,SessionAction,Hours,Availability,PatientCalendar,PatientCalendarAction,LinkCode,LinkPerson,LegacyCalendarAction,CalendarBlocks,CalendarBlockDetail
from core.calendar_followups import RoomSuggestions, PendingFollowups, PendingFollowupDetail
urlpatterns += [
 path('api/v1/staff/calendar/',CalendarFeed.as_view()),
 path('api/v1/staff/calendar/people/',People.as_view()),
 path('api/v1/staff/calendar/bookings/',Bookings.as_view()),
 path('api/v1/staff/calendar/availability/',Availability.as_view()),
 path('api/v1/staff/calendar/blocks/',CalendarBlocks.as_view()),
 path('api/v1/staff/calendar/blocks/<int:pk>/',CalendarBlockDetail.as_view()),
 path('api/v1/staff/calendar/room/',RoomSuggestions.as_view()),
 path('api/v1/staff/calendar/followups/',PendingFollowups.as_view()),
 path('api/v1/staff/calendar/followups/<uuid:public_id>/',PendingFollowupDetail.as_view()),
 path('api/v1/staff/calendar/sessions/<uuid:public_id>/',SessionAction.as_view()),
 path('api/v1/staff/calendar/legacy/<int:pk>/',LegacyCalendarAction.as_view()),
 path('api/v1/staff/calendar/resources/<int:pk>/hours/',Hours.as_view()),
 path('api/v1/staff/calendar/people/<int:pk>/link/',LinkPerson.as_view()),
 path('api/v1/public/calendar/',PatientCalendar.as_view()),
 path('api/v1/public/calendar/<uuid:public_id>/',PatientCalendarAction.as_view()),
 path('api/v1/public/calendar/link-code/',LinkCode.as_view()),
]

from core import clinical_coordination as cc, clinical_devices as cd, clinical_files as cf, clinical_views as cv
urlpatterns += [
    path('api/v1/clinical/episodes/', cv.Episodes.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/', cv.EpisodeView.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/team/', cv.EpisodeTeam.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/authorizations/', cv.EpisodeAuthorizations.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/sessions/', cv.EpisodeSession.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/notes/', cv.EpisodeNotes.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/notes/<uuid:note_id>/', cv.NoteView.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/notes/<uuid:note_id>/review/', cv.NoteReview.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/files/', cf.ClinicalFiles.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/files/<uuid:file_id>/', cf.ClinicalFileView.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/files/<uuid:file_id>/chunks/<int:offset>/', cf.ClinicalChunk.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/files/<uuid:file_id>/finish/', cf.ClinicalFinish.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/files/<uuid:file_id>/review/', cf.ClinicalFileReview.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/files/<uuid:file_id>/content/', cf.ClinicalFileContent.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/coordination/', cc.EpisodeCoordination.as_view()),
    path('api/v1/clinical/coordination/people/<int:person_id>/services/<int:service_id>/sites/<int:site_id>/', cc.CalendarCoordination.as_view()),
    path('api/v1/clinical/coordination/people/<int:person_id>/services/<int:service_id>/sites/<int:site_id>/suggestions/', cc.CalendarSuggestions.as_view()),
    path('api/v1/clinical/devices/proof/', cd.DeviceProof.as_view()),
]
urlpatterns += [path('api/v1/clinical/devices/status/<int:school_id>/', cd.DeviceStatus.as_view())]
urlpatterns += [
    path('api/v1/clinical/archive/people/', cv.ArchivePeople.as_view()),
    path('api/v1/clinical/appointments/<uuid:session_id>/', cv.AppointmentClinicalAccess.as_view()),
]

urlpatterns += [
    path('api/v1/clinical/access/', cv.ClinicalAccess.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/historical-continuity/', cv.HistoricalContinuity.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/attendance-review/', cv.AttendanceReview.as_view()),
]
urlpatterns += [path('api/v1/clinical/archive/manifest/', cf.ArchiveManifest.as_view())]

urlpatterns += [
    path('api/v1/clinical/appointments/ready/', cv.ReadyAppointments.as_view()),
    path('api/v1/clinical/episodes/<uuid:episode_id>/notes/<uuid:note_id>/paper/', cv.NotePaper.as_view()),
]
