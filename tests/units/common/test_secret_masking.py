import json

import pytest

from optics_framework.common.events import Event, EventStatus, redact_event
from optics_framework.common.logging_config import mask_secrets, redact_secret_values, register_secret
from optics_framework.common.models import ElementData


def test_a_marked_element_stays_masked_after_the_first_stored_value():
    elements = ElementData()
    elements.add_element("pin", "@:5555")
    register_secret(elements.secrets, "title", "Backpack")

    assert mask_secrets("PIN 5555") == "PIN ****"


def test_redaction_keeps_lookup_times_valid_json_when_a_secret_matches_its_digits():
    secrets = set()
    register_secret(secrets, "password", "12.5")
    event = Event(
        entity_type="keyword",
        entity_id="step-1",
        name="Press Element",
        status=EventStatus.RUNNING,
        extra={"lookup_times": json.dumps({"Element": 12.5})},
    )

    redacted = redact_event(event)

    assert json.loads(redacted.extra["lookup_times"]) == {"Element": 12.5}


@pytest.mark.parametrize(("text", "expected"), [
    ("GET https://user:hunter2@example.com/v1", "GET https://user:****@example.com/v1"),
    ("http://alice:secret@host:8080", "http://alice:****@host:8080"),
    ("?api_key=abc123&page=2", "?api_key=****&page=2"),
    ("?token=xyz&x=1", "?token=****&x=1"),
    # Neither a port nor an ordinary query parameter is a secret.
    ("http://host:8080/v1?page=2&monkey=1", "http://host:8080/v1?page=2&monkey=1"),
])
def test_a_password_in_a_url_and_a_secret_query_parameter_are_masked(text, expected):
    assert mask_secrets(text) == expected


def test_redaction_hides_secret_named_values_at_any_depth_but_not_env_variable_names():
    payload = {
        "outer": {"password": "hunter2", "kept": "hunter2"},
        "api_token": "hunter2",
        "api_key_env": "MY_API_KEY",
    }

    assert redact_secret_values(payload) == {
        "outer": {"password": "****", "kept": "hunter2"},
        "api_token": "****",
        "api_key_env": "MY_API_KEY",
    }
