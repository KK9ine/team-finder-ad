import json

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from users.models import User, Skill, UserSkill
from .forms import ProjectForm
from .models import Project


def project_list(request):
    projects_qs = Project.objects.filter(status="open").order_by("-created_at")
    paginator = Paginator(projects_qs, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    return render(request, "projects/project_list.html", {"projects": page_obj})


def project_detail(request, project_id):
    project = get_object_or_404(Project, id=project_id)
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
    project = get_object_or_404(Project, id=project_id)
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
    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user or project.status != "open":
        return JsonResponse({"status": "error"}, status=400)
    project.status = "closed"
    project.save()
    return JsonResponse({"status": "ok", "project_status": "closed"})


@login_required
def toggle_participate(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if project.status != "open":
        return JsonResponse(
            {"status": "error", "message": "Нельзя участвовать в закрытом проекте"},
            status=400,
        )

    if request.user == project.owner:
        return JsonResponse(
            {"status": "error", "message": "Автор не может покинуть проект"}, status=400
        )

    if request.user in project.participants.all():
        project.participants.remove(request.user)
        is_participating = False
    else:
        project.participants.add(request.user)
        is_participating = True

    return JsonResponse(
        {
            "status": "ok",
            "is_participating": is_participating,
            "participants_count": project.participants.count(),
        }
    )


def project_skill_autocomplete(request):
    q = request.GET.get("q", "")
    skills = Skill.objects.filter(name__istartswith=q).order_by("name")[:10]
    data = [{"id": s.id, "name": s.name} for s in skills]
    return JsonResponse(data, safe=False)


@login_required
def project_add_skill(request, project_id):
    user_id = project_id
    if request.user.id != user_id:
        return JsonResponse({"error": "Forbidden"}, status=403)

    user = get_object_or_404(User, id=user_id)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    skill_id = data.get("skill_id")
    skill_name = data.get("name")
    created = False
    added = False
    skill = None

    try:
        if skill_id:
            skill = Skill.objects.get(id=skill_id)
        elif skill_name:
            skill, created = Skill.objects.get_or_create(name=skill_name.strip())
        else:
            return JsonResponse({"error": "No skill identifier provided"}, status=400)

        if skill:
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
    except Skill.DoesNotExist:
        return JsonResponse({"error": "Skill not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@login_required
def project_remove_skill(request, project_id, skill_id):
    user_id = project_id
    if request.user.id != user_id:
        return JsonResponse({"error": "Forbidden"}, status=403)

    user = get_object_or_404(User, id=user_id)
    skill = get_object_or_404(Skill, id=skill_id)

    deleted, _ = UserSkill.objects.filter(user=user, skill=skill).delete()
    if deleted:
        return JsonResponse({"status": "ok"})
    else:
        return JsonResponse({"error": "Skill not found for user"}, status=404)
