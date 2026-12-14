# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Unit tests for the PollyWrapper class using botocore.stub.Stubber.
Tests every wrapper method with a success case and an error case.
"""

from datetime import datetime, timezone
from io import BytesIO

import boto3
import pytest
from botocore.stub import Stubber

from polly_tagging_wrapper import PollyWrapper

# --- Shared constants that satisfy Polly's service-model constraints ---

LEXICON_NAME = "TestLexicon"
LEXICON_ARN = "arn:aws:polly:us-east-1:123456789012:lexicon/TestLexicon"
LEXICON_CONTENT = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<lexicon version="1.0" xmlns="http://www.w3.org/2005/01/pronunciation-lexicon" '
    'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
    'xsi:schemaLocation="http://www.w3.org/2005/01/pronunciation-lexicon '
    'http://www.w3.org/TR/2007/CR-pronunciation-lexicon-20071212/pls.xsd" '
    'alphabet="ipa" xml:lang="en-US">'
    "<lexeme><grapheme>W3C</grapheme><alias>World Wide Web Consortium</alias></lexeme>"
    "</lexicon>"
)
SAMPLE_TAGS = {"Environment": "Development", "Project": "PollyTagDemo"}
SAMPLE_VOICE = {
    "Gender": "Female",
    "Id": "Joanna",
    "LanguageCode": "en-US",
    "LanguageName": "US English",
    "Name": "Joanna",
    "SupportedEngines": ["neural", "standard"],
}
NOW = datetime.now(timezone.utc)


@pytest.fixture
def polly_stubber():
    """Create a Polly client with Stubber and a PollyWrapper."""
    client = boto3.client("polly", region_name="us-east-1")
    stubber = Stubber(client)
    wrapper = PollyWrapper(client)
    stubber.activate()
    yield wrapper, stubber
    stubber.deactivate()


# -------------------------------------------------------------------------
# describe_voices
# -------------------------------------------------------------------------
class TestDescribeVoices:
    def test_success(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_response(
            "describe_voices",
            {"Voices": [SAMPLE_VOICE]},
            {"LanguageCode": "en-US"},
        )
        voices = wrapper.describe_voices(language_code="en-US")
        assert len(voices) == 1
        assert voices[0]["Name"] == "Joanna"
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "describe_voices",
            service_error_code="ServiceFailureException",
            service_message="Service failure",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.describe_voices()
        assert exc_info.value.response["Error"]["Code"] == "ServiceFailureException"


# -------------------------------------------------------------------------
# put_lexicon
# -------------------------------------------------------------------------
class TestPutLexicon:
    def test_success_with_tags(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_response(
            "put_lexicon",
            {},
            {"Name": LEXICON_NAME, "Content": LEXICON_CONTENT, "Tags": SAMPLE_TAGS},
        )
        wrapper.put_lexicon(LEXICON_NAME, LEXICON_CONTENT, tags=SAMPLE_TAGS)
        stubber.assert_no_pending_responses()

    def test_success_without_tags(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_response(
            "put_lexicon",
            {},
            {"Name": LEXICON_NAME, "Content": LEXICON_CONTENT},
        )
        wrapper.put_lexicon(LEXICON_NAME, LEXICON_CONTENT)
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "put_lexicon",
            service_error_code="InvalidLexiconException",
            service_message="Invalid lexicon",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.put_lexicon(LEXICON_NAME, LEXICON_CONTENT)
        assert exc_info.value.response["Error"]["Code"] == "InvalidLexiconException"


# -------------------------------------------------------------------------
# get_lexicon
# -------------------------------------------------------------------------
class TestGetLexicon:
    def test_success(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_response(
            "get_lexicon",
            {
                "Lexicon": {"Name": LEXICON_NAME, "Content": LEXICON_CONTENT},
                "LexiconAttributes": {
                    "Alphabet": "ipa",
                    "LanguageCode": "en-US",
                    "LastModified": NOW,
                    "LexemesCount": 1,
                    "LexiconArn": LEXICON_ARN,
                    "Size": len(LEXICON_CONTENT),
                },
            },
            {"Name": LEXICON_NAME},
        )
        response = wrapper.get_lexicon(LEXICON_NAME)
        assert response["LexiconAttributes"]["LexiconArn"] == LEXICON_ARN
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "get_lexicon",
            service_error_code="LexiconNotFoundException",
            service_message="Lexicon not found",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.get_lexicon(LEXICON_NAME)
        assert exc_info.value.response["Error"]["Code"] == "LexiconNotFoundException"


# -------------------------------------------------------------------------
# list_tags_for_resource
# -------------------------------------------------------------------------
class TestListTagsForResource:
    def test_success(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_response(
            "list_tags_for_resource",
            {"Tags": SAMPLE_TAGS},
            {"ResourceArn": LEXICON_ARN},
        )
        tags = wrapper.list_tags_for_resource(LEXICON_ARN)
        assert tags == SAMPLE_TAGS
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "list_tags_for_resource",
            service_error_code="ResourceNotFoundException",
            service_message="Resource not found",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.list_tags_for_resource(LEXICON_ARN)
        assert exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"


# -------------------------------------------------------------------------
# tag_resource
# -------------------------------------------------------------------------
class TestTagResource:
    def test_success(self, polly_stubber):
        wrapper, stubber = polly_stubber
        new_tags = {"Team": "TextToSpeech"}
        stubber.add_response(
            "tag_resource",
            {},
            {"ResourceArn": LEXICON_ARN, "Tags": new_tags},
        )
        wrapper.tag_resource(LEXICON_ARN, new_tags)
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "tag_resource",
            service_error_code="ResourceNotFoundException",
            service_message="Resource not found",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.tag_resource(LEXICON_ARN, {"Team": "TextToSpeech"})
        assert exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"


# -------------------------------------------------------------------------
# untag_resource
# -------------------------------------------------------------------------
class TestUntagResource:
    def test_success(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_response(
            "untag_resource",
            {},
            {"ResourceArn": LEXICON_ARN, "TagKeys": ["Project"]},
        )
        wrapper.untag_resource(LEXICON_ARN, ["Project"])
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "untag_resource",
            service_error_code="ResourceNotFoundException",
            service_message="Resource not found",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.untag_resource(LEXICON_ARN, ["Project"])
        assert exc_info.value.response["Error"]["Code"] == "ResourceNotFoundException"


# -------------------------------------------------------------------------
# synthesize_speech
# -------------------------------------------------------------------------
class TestSynthesizeSpeech:
    def test_success(self, polly_stubber):
        wrapper, stubber = polly_stubber
        audio_bytes = b"\x00\x01\x02\x03"
        stubber.add_response(
            "synthesize_speech",
            {
                "AudioStream": BytesIO(audio_bytes),
                "ContentType": "audio/mpeg",
                "RequestCharacters": 31,
            },
            {
                "Text": "The W3C maintains web standards.",
                "OutputFormat": "mp3",
                "VoiceId": "Joanna",
                "Engine": "neural",
                "LexiconNames": [LEXICON_NAME],
            },
        )
        response = wrapper.synthesize_speech(
            text="The W3C maintains web standards.",
            output_format="mp3",
            voice_id="Joanna",
            engine="neural",
            lexicon_names=[LEXICON_NAME],
        )
        assert response["ContentType"] == "audio/mpeg"
        assert response["RequestCharacters"] == 31
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "synthesize_speech",
            service_error_code="TextLengthExceededException",
            service_message="Text too long",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.synthesize_speech(
                text="Hello",
                output_format="mp3",
                voice_id="Joanna",
            )
        assert exc_info.value.response["Error"]["Code"] == "TextLengthExceededException"


# -------------------------------------------------------------------------
# list_lexicons
# -------------------------------------------------------------------------
class TestListLexicons:
    def test_success(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_response(
            "list_lexicons",
            {
                "Lexicons": [
                    {
                        "Name": LEXICON_NAME,
                        "Attributes": {
                            "Alphabet": "ipa",
                            "LanguageCode": "en-US",
                            "LastModified": NOW,
                            "LexemesCount": 1,
                            "LexiconArn": LEXICON_ARN,
                            "Size": 100,
                        },
                    }
                ]
            },
            {},
        )
        lexicons = wrapper.list_lexicons()
        assert len(lexicons) == 1
        assert lexicons[0]["Name"] == LEXICON_NAME
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "list_lexicons",
            service_error_code="InvalidNextTokenException",
            service_message="Invalid token",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.list_lexicons()
        assert exc_info.value.response["Error"]["Code"] == "InvalidNextTokenException"


# -------------------------------------------------------------------------
# delete_lexicon
# -------------------------------------------------------------------------
class TestDeleteLexicon:
    def test_success(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_response(
            "delete_lexicon",
            {},
            {"Name": LEXICON_NAME},
        )
        wrapper.delete_lexicon(LEXICON_NAME)
        stubber.assert_no_pending_responses()

    def test_error(self, polly_stubber):
        wrapper, stubber = polly_stubber
        stubber.add_client_error(
            "delete_lexicon",
            service_error_code="LexiconNotFoundException",
            service_message="Lexicon not found",
        )
        with pytest.raises(Exception) as exc_info:
            wrapper.delete_lexicon(LEXICON_NAME)
        assert exc_info.value.response["Error"]["Code"] == "LexiconNotFoundException"


# -------------------------------------------------------------------------
# from_client
# -------------------------------------------------------------------------
class TestFromClient:
    def test_from_client(self, monkeypatch):
        monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
        monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
        monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
        wrapper = PollyWrapper.from_client()
        assert wrapper.polly_client.meta.service_model.service_name == "polly"
