# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the Polly Tagris integration scenario, using a mocked wrapper.
"""

import io
import os
import re
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from polly_tagris_scenario import (
    EXPECTED_ADDED_TAGS,
    EXPECTED_FINAL_TAGS,
    EXPECTED_INITIAL_TAGS,
    PollyTagrisScenario,
)

ARN = "arn:aws:polly:us-east-1:123456789012:lexicon/TagDemo"


def make_wrapper(tag_responses):
    wrapper = MagicMock()
    wrapper.get_lexicon.return_value = {"LexiconAttributes": {"LexiconArn": ARN}}
    wrapper.list_tags_for_resource.side_effect = tag_responses
    wrapper.synthesize_speech.return_value = {
        "ContentType": "audio/mpeg",
        "RequestCharacters": 5,
        "AudioStream": io.BytesIO(b"audio"),
    }
    wrapper.list_lexicons.return_value = []
    return wrapper


def good_tags():
    return [
        dict(EXPECTED_INITIAL_TAGS),
        {**EXPECTED_INITIAL_TAGS, **EXPECTED_ADDED_TAGS},
        dict(EXPECTED_FINAL_TAGS),
    ]


def client_error(code):
    return ClientError({"Error": {"Code": code, "Message": "x"}}, "Op")


def test_lexicon_name_is_unique_and_valid():
    names = {PollyTagrisScenario(MagicMock()).lexicon_name for _ in range(20)}
    assert len(names) == 20
    assert all(re.fullmatch(r"[0-9A-Za-z]{1,20}", name) for name in names)


def test_run_success_deletes_own_lexicon():
    wrapper = make_wrapper(good_tags())
    scenario = PollyTagrisScenario(wrapper)
    scenario.run()
    wrapper.delete_lexicon.assert_called_once_with(scenario.lexicon_name)


@pytest.mark.parametrize(
    "bad_index, bad_tags",
    [
        (0, {"Environment": "Development"}),
        (1, {**EXPECTED_INITIAL_TAGS, "Team": "UnexpectedTeam"}),
        (2, {**EXPECTED_FINAL_TAGS, "Project": "PollyTagDemo"}),
    ],
)
def test_run_raises_on_tag_mismatch(bad_index, bad_tags):
    responses = good_tags()
    responses[bad_index] = bad_tags
    wrapper = make_wrapper(responses)
    scenario = PollyTagrisScenario(wrapper)
    with pytest.raises(RuntimeError, match="Expected .* but found"):
        scenario.run()
    # The lexicon was created by this run, so it is still cleaned up.
    wrapper.delete_lexicon.assert_called_once_with(scenario.lexicon_name)


def test_cleanup_skips_delete_when_put_lexicon_fails():
    wrapper = make_wrapper(good_tags())
    wrapper.put_lexicon.side_effect = client_error("ValidationException")
    scenario = PollyTagrisScenario(wrapper)
    with pytest.raises(ClientError):
        scenario.run()
    wrapper.delete_lexicon.assert_not_called()


def test_run_raises_when_cleanup_fails_and_removes_audio():
    wrapper = make_wrapper(good_tags())
    wrapper.delete_lexicon.side_effect = client_error("AccessDeniedException")
    scenario = PollyTagrisScenario(wrapper)
    with pytest.raises(RuntimeError, match=scenario.lexicon_name):
        scenario.run()
    assert scenario.audio_path is not None
    assert not os.path.exists(scenario.audio_path)


def test_cleanup_tolerates_lexicon_already_deleted():
    wrapper = make_wrapper(good_tags())
    wrapper.delete_lexicon.side_effect = client_error("LexiconNotFoundException")
    PollyTagrisScenario(wrapper).run()


def test_run_raises_and_removes_audio_when_connection_lost_during_delete():
    wrapper = make_wrapper(good_tags())
    wrapper.delete_lexicon.side_effect = EndpointConnectionError(
        endpoint_url="https://polly.us-east-1.amazonaws.com"
    )
    scenario = PollyTagrisScenario(wrapper)
    with pytest.raises(RuntimeError, match=scenario.lexicon_name) as exc_info:
        scenario.run()
    assert isinstance(exc_info.value.__cause__, EndpointConnectionError)
    assert scenario.audio_path is not None
    assert not os.path.exists(scenario.audio_path)


def test_audio_removed_when_delete_raises_unexpected_error():
    wrapper = make_wrapper(good_tags())
    wrapper.delete_lexicon.side_effect = ValueError("unexpected")
    scenario = PollyTagrisScenario(wrapper)
    with pytest.raises(ValueError):
        scenario.run()
    assert not os.path.exists(scenario.audio_path)
