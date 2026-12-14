from types import SimpleNamespace
from app.modules.administration.router import INDUSTRY_TEMPLATES
from app.modules.search.router import _has_perm


def test_all_11_industry_templates_configured():
    expected = {
        "MANUFACTURING",
        "RETAIL",
        "WHOLESALE",
        "DISTRIBUTION",
        "CONSTRUCTION",
        "IT_SERVICES",
        "HEALTHCARE",
        "EDUCATION",
        "HOSPITALITY",
        "LOGISTICS",
        "PROFESSIONAL_SERVICES",
    }
    assert expected.issubset(set(INDUSTRY_TEMPLATES.keys()))
    for code, tpl in INDUSTRY_TEMPLATES.items():
        assert tpl["code"] == code
        assert len(tpl["priority_modules"]) >= 3
        assert len(tpl["default_workflows"]) >= 3


def test_universal_search_enforces_rbac_permissions():
    restricted_user = SimpleNamespace(permissions={"inventory:product:read"})
    admin_user = SimpleNamespace(permissions={"*"})

    assert _has_perm(restricted_user, "inventory:product:read") is True
    assert _has_perm(restricted_user, "hr:employee:read") is False
    assert _has_perm(restricted_user, "finance:journal:read") is False
    assert _has_perm(admin_user, "hr:employee:read") is True
