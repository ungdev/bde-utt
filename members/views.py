from collections import defaultdict

from django.shortcuts import render
from django.contrib.auth.models import User
from .models import RoleCode, Team, TeamTemplate, UserTeam, UserTeamTemplate
from utils.views import common_data
from typing import TypedDict, cast


class TeamWithMembersTemplate(TeamTemplate):
    members: list[UserTeamTemplate]


def _can_create_member_profiles(user) -> bool:
    return bool(
        user.is_authenticated
        and user.is_active
        and user.is_staff
        and user.has_perm("members.add_userprofile")
    )


def board(request):
    members = list(
        UserTeam.objects.select_related("user", "user__userprofile").filter(
            team__name="Bureau"
        )
    )
    role_order: list[RoleCode] = [role for role, _ in UserTeam.ROLES]
    members.sort(
        key=lambda m: (
            role_order.index(m.role) if m.role in role_order else len(role_order),
            cast(User, m.user).last_name,
        ),
    )

    other_teams_by_user: dict[int, list[UserTeam]] = defaultdict(list)
    other_teams = UserTeam.objects.exclude(team__name="Bureau").filter(
        user_id__in=[member.user_id for member in members]
    )
    for user_team in other_teams.select_related("team"):
        other_teams_by_user[user_team.user_id].append(user_team)

    return render(
        request,
        "board/main.html",
        {
            **common_data(request),
            "can_create_member_profiles": _can_create_member_profiles(request.user),
            "members": [
                {
                    **member.to_template(),
                    "other_teams": other_teams_by_user.get(member.user_id, []),
                }
                for member in members
            ],
        },
    )


def members(request):
    teams = list(Team.objects.exclude(name="Bureau"))
    users_team = UserTeam.objects.exclude(team__name="Bureau").select_related(
        "user",
        "team",
        "user__userprofile",
    )

    role_order: list[RoleCode] = [role for role, _ in UserTeam.ROLES]
    members_by_team: dict[int, list[UserTeam]] = defaultdict(list)
    for user_team in users_team:
        members_by_team[user_team.team_id].append(user_team)

    teams_with_members: list[TeamWithMembersTemplate] = []
    for team in teams:
        team_members = [
            user_team.to_template()
            for user_team in members_by_team.get(team.pk, [])
        ]
        teams_with_members.append(
            {
                **team.to_template(),
                "members": sorted(
                    team_members,
                    key=lambda member: (
                        role_order.index(member["role"]),
                        member["last_name"].lower(),
                    ),
                ),
            }
        )
    teams_with_members.sort(key=lambda team: team["name"].lower())

    return render(
        request,
        "members/main.html",
        {
            **common_data(request),
            "can_create_member_profiles": _can_create_member_profiles(request.user),
            "teams": teams_with_members,
        },
    )
