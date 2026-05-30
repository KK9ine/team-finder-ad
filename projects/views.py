import json
from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import redirect, render

from users.models import Skill, User, UserSkill

from .forms import ProjectForm
from .models import Project

PROJECT_STATUS_OPEN = "open"
PROJECT_STATUS_CLOSED = "closed"
SKILL_AUTOCOMPLETE_LIMIT = 10
PROJECTS_PER_PAGE = 12


def get_paginated_page(request, queryset, per_page=PROJECTS_PER_PAGE):
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get("page")
    return paginator.get_page(page_number)


def project_list(request):
    projects_qs = Project.objects.filter(status=PROJECT_STATUS_OPEN).order_by(
        "-created_at"
    )
    page_obj = get_paginated_page(request, projects_qs)
    return render(request, "projects/project_list.html", {"projects": page_obj})


def project_detail(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if project is None:
        return JsonResponse({"error": "Project not found"}, status=HTTPStatus.NOT_FOUND)
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def create_project(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            project.participants.add(request.user)
            return redirect("projects:project_detail", project_id=project.id)
    else:
        form = ProjectForm()
    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": False}
    )


@login_required
def edit_project(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if project is None:
        return JsonResponse({"error": "Project not found"}, status=HTTPStatus.NOT_FOUND)
    if project.owner != request.user:
        return redirect("projects:project_detail", project_id=project.id)
    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:project_detail", project_id=project.id)
    else:
        form = ProjectForm(instance=project)
    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": True}
    )


@login_required
def complete_project(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if project is None:
        return JsonResponse({"error": "Project not found"}, status=HTTPStatus.NOT_FOUND)
    if project.owner != request.user or project.status != PROJECT_STATUS_OPEN:
        return JsonResponse({"status": "error"}, status=HTTPStatus.BAD_REQUEST)
    project.status = PROJECT_STATUS_CLOSED
    project.save()
    return JsonResponse({"status": "ok", "project_status": PROJECT_STATUS_CLOSED})


@login_required
def toggle_participate(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if project is None:
        return JsonResponse({"error": "Project not found"}, status=HTTPStatus.NOT_FOUND)

    if project.status != PROJECT_STATUS_OPEN:
        return JsonResponse(
            {"status": "error", "message": "Нельзя участвовать в закрытом проекте"},
            status=HTTPStatus.BAD_REQUEST,
        )

    if request.user == project.owner:
        return JsonResponse(
            {"status": "error", "message": "Автор не может покинуть проект"},
            status=HTTPStatus.BAD_REQUEST,
        )

    is_participating = project.participants.filter(id=request.user.id).exists()

    if is_participating:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)

    return JsonResponse(
        {
            "status": "ok",
            "is_participating": not is_participating,
            "participants_count": project.participants.count(),
        }
    )


def project_skill_autocomplete(request):
    query = request.GET.get("q", "")
    skills = Skill.objects.filter(name__istartswith=query).order_by("name")[
        :SKILL_AUTOCOMPLETE_LIMIT
    ]
    data = [{"id": skill.id, "name": skill.name} for skill in skills]
    return JsonResponse(data, safe=False)


@login_required
def project_add_skill(request, project_id):
    user_id = project_id
    if request.user.id != user_id:
        return JsonResponse({"error": "Forbidden"}, status=HTTPStatus.FORBIDDEN)

    user = User.objects.filter(id=user_id).first()
    if user is None:
        return JsonResponse({"error": "User not found"}, status=HTTPStatus.NOT_FOUND)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=HTTPStatus.BAD_REQUEST)

    skill_id = data.get("skill_id")
    skill_name = data.get("name")

    if not skill_id and not skill_name:
        return JsonResponse(
            {"error": "No skill identifier provided"},
            status=HTTPStatus.BAD_REQUEST,
        )

    created = False
    added = False
    skill = None

    if skill_id:
        skill = Skill.objects.filter(id=skill_id).first()
        if skill is None:
            return JsonResponse(
                {"error": "Skill not found"}, status=HTTPStatus.NOT_FOUND
            )
    else:
        skill, created = Skill.objects.get_or_create(name=skill_name.strip())

    if not UserSkill.objects.filter(user=user, skill=skill).exists():
        UserSkill.objects.create(user=user, skill=skill)
        added = True

    return JsonResponse(
        {
            "id": skill.id if skill else None,
            "name": skill.name if skill else None,
            "created": created,
            "added": added,
        }
    )


@login_required
def project_remove_skill(request, project_id, skill_id):
    user_id = project_id
    if request.user.id != user_id:
        return JsonResponse({"error": "Forbidden"}, status=HTTPStatus.FORBIDDEN)

    user = User.objects.filter(id=user_id).first()
    if user is None:
        return JsonResponse({"error": "User not found"}, status=HTTPStatus.NOT_FOUND)

    skill = Skill.objects.filter(id=skill_id).first()
    if skill is None:
        return JsonResponse({"error": "Skill not found"}, status=HTTPStatus.NOT_FOUND)

    deleted, _ = UserSkill.objects.filter(user=user, skill=skill).delete()
    if deleted:
        return JsonResponse({"status": "ok"})

    return JsonResponse(
        {"error": "Skill not found for user"}, status=HTTPStatus.NOT_FOUND
    )
