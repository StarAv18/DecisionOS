import pytest
from neon_check import ORG, PROJECT, BRANCH, verify


def responses():
    return {
        "": {"project": {"id": PROJECT, "org_id": ORG}},
        f"/branches/{BRANCH}": {"branch": {"id": BRANCH, "project_id": PROJECT}},
        "/endpoints": {
            "endpoints": [
                {
                    "branch_id": BRANCH,
                    "project_id": PROJECT,
                    "type": "read_write",
                    "host": "writer.example.invalid",
                },
                {
                    "branch_id": BRANCH,
                    "project_id": PROJECT,
                    "type": "read_only",
                    "host": "reader.example.invalid",
                },
                {
                    "branch_id": "other",
                    "project_id": PROJECT,
                    "type": "read_write",
                    "host": "unrelated.example.invalid",
                },
            ]
        },
    }


def test_only_verified_writer():
    assert verify(responses().__getitem__) == ["writer.example.invalid"]


@pytest.mark.parametrize(
    "path,field",
    [
        ("", "org_id"),
        ("", "id"),
        (f"/branches/{BRANCH}", "id"),
        (f"/branches/{BRANCH}", "project_id"),
    ],
)
def test_reject_wrong_target(path, field):
    data = responses()
    data[path]["branch" if path else "project"][field] = "wrong"
    with pytest.raises(ValueError):
        verify(data.__getitem__)
