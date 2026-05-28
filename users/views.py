from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from .forms import RegistrationForm, CustomLoginForm, ProfileEditForm
from .models import User, Skill, UserSkill


def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("/projects/list/")
    else:
        form = RegistrationForm()
    return render(request, "users/register.html", {"form": form})


def user_login(request):
    if request.method == "POST":
        form = CustomLoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("/projects/list/")
    else:
        form = CustomLoginForm()
    return render(request, "users/login.html", {"form": form})


@login_required
def user_logout(request):
    logout(request)
    return redirect("/projects/list/")


def user_detail(request, user_id):
    profile_user = get_object_or_404(User, id=user_id, is_active=True)
    skills = Skill.objects.filter(skill_users__user=profile_user)
    return render(
        request,
        "users/user-details.html",
        {
            "profile_user": profile_user,
            "skills": skills,
        },
    )


@login_required
def edit_profile(request):
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("users:user_detail", user_id=request.user.id)
    else:
        form = ProfileEditForm(instance=request.user)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            return redirect("users:user_detail", user_id=request.user.id)
    else:
        form = PasswordChangeForm(request.user)
    return render(request, "users/change_password.html", {"form": form})


def users_list(request):
    users_qs = User.objects.filter(is_active=True).order_by("-created_at")
    all_skills = Skill.objects.all()
    active_skill = None

    skill_name = request.GET.get("skill")
    if skill_name:
        active_skill = get_object_or_404(Skill, name=skill_name)
        users_qs = users_qs.filter(user_skills__skill=active_skill).distinct()

    paginator = Paginator(users_qs, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "users/participants.html",
        {
            "participants": page_obj,
            "all_skills": all_skills,
            "active_skill": active_skill,
        },
    )





@login_required
def skill_autocomplete(request):
    q = request.GET.get("q", "")
    skills = Skill.objects.filter(name__istartswith=q)[:10]
    data = [{"id": s.id, "name": s.name} for s in skills]
    return JsonResponse(data, safe=False)


@login_required
def add_user_skill(request, user_id):
    if request.user.id != user_id:
        return JsonResponse({"error": "Forbidden"}, status=403)
    user = get_object_or_404(User, id=user_id)
    skill_id = request.POST.get("skill_id")
    skill_name = request.POST.get("name")
    created = False
    added = False
    skill = None

    if skill_id:
        skill = get_object_or_404(Skill, id=skill_id)
    elif skill_name:
        skill, created = Skill.objects.get_or_create(name=skill_name.strip())

    if skill:
        if not UserSkill.objects.filter(user=user, skill=skill).exists():
            UserSkill.objects.create(user=user, skill=skill)
            added = True
        else:
            added = False
    return JsonResponse(
        {
            "id": skill.id if skill else None,
            "name": skill.name if skill else None,
            "created": created,
            "added": added,
        }
    )


@login_required
def remove_user_skill(request, user_id, skill_id):
    if request.user.id != user_id:
        return JsonResponse({"error": "Forbidden"}, status=403)
    user = get_object_or_404(User, id=user_id)
    skill = get_object_or_404(Skill, id=skill_id)
    UserSkill.objects.filter(user=user, skill=skill).delete()
    return JsonResponse({"status": "ok"})
