from fastapi import APIRouter

from app.api.v1.routes import stripe_webhooks

from .routes import (
    academic_terms,
    admin_schools,
    attendance,
    auth,
    behaviour,
    billing,
    calendar,
    classes,
    enquiries,
    health,
    medical,
    parent_portal,
    parents,
    performance,
    planning,
    registers,
    sick_bay,
    staff,
    staff_qualifications,
    staff_records,
    student_cards,
    students,
    subjects,
    tenant_profile,
    tenants,
    timetables,
    users,
    workspaces,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(admin_schools.router, prefix="/admin/schools", tags=["admin"])
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["workspaces"])
api_router.include_router(stripe_webhooks.router, prefix="/stripe", tags=["stripe"])
api_router.include_router(billing.router, prefix="/billing", tags=["billing"])
api_router.include_router(enquiries.router, tags=["enquiries"])
api_router.include_router(tenant_profile.router, prefix="/profile", tags=["profile"])
api_router.include_router(tenant_profile.router, prefix="/profile/fees", tags=["profile"])
api_router.include_router(students.router, prefix="/students", tags=["students"])
api_router.include_router(parents.router, prefix="/parents", tags=["parents"])
api_router.include_router(classes.router, prefix="/classes", tags=["classes"])
api_router.include_router(subjects.router, prefix="/subjects", tags=["subjects"])
api_router.include_router(staff.router, prefix="/staff", tags=["staff"])
api_router.include_router(
    staff_qualifications.router,
    prefix="/staff/{staff_id}/qualifications",
    tags=["staff"],
)
api_router.include_router(staff_records.router, prefix="/staff/{staff_id}", tags=["staff"])
api_router.include_router(academic_terms.router, prefix="/terms", tags=["terms"])
api_router.include_router(timetables.router, prefix="/timetables", tags=["timetables"])
api_router.include_router(performance.router, prefix="/performance", tags=["performance"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["tenants"])
api_router.include_router(medical.router, prefix="/students/{student_id}/medical", tags=["medical"])
api_router.include_router(
    behaviour.router, prefix="/students/{student_id}/behaviour", tags=["behaviour"]
)
api_router.include_router(
    attendance.router, prefix="/students/{student_id}/attendance", tags=["attendance"]
)
api_router.include_router(
    student_cards.router, prefix="/students/{student_id}/card", tags=["students"]
)
api_router.include_router(registers.router, prefix="/attendance", tags=["attendance"])
api_router.include_router(registers.push_router, prefix="/push-tokens", tags=["notifications"])
api_router.include_router(calendar.router, prefix="/calendar", tags=["calendar"])
api_router.include_router(planning.router, prefix="/planning", tags=["planning"])
api_router.include_router(sick_bay.router, prefix="/sick-bay", tags=["sick bay"])
api_router.include_router(parent_portal.router, prefix="/parent", tags=["parents"])
api_router.include_router(parent_portal.invite_router, prefix="/parent-invites", tags=["parents"])


# api_router.include_router(members.router, prefix="/members", tags=["members"])
