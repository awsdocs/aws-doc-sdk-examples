# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Wrapper class for Amazon Polly operations, demonstrating the Tagris integration
feature for tagging lexicon resources.

This module encapsulates Amazon Polly API calls including the new tagging
operations (TagResource, UntagResource, ListTagsForResource) and the
enhanced PutLexicon with Tags support.
"""

import logging
from typing import Optional

import boto3
from botocore.client import BaseClient
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


# snippet-start:[python.example_code.polly.PollyWrapper.decl]
class PollyWrapper:
    """Encapsulates Amazon Polly operations."""

    def __init__(self, polly_client: BaseClient):
        """
        Initializes the PollyWrapper with an Amazon Polly client.

        :param polly_client: A Boto3 Amazon Polly client.
        """
        self.polly_client = polly_client

    @classmethod
    def from_client(cls) -> "PollyWrapper":
        """
        Creates a PollyWrapper instance with a default Amazon Polly client.

        :return: An instance of PollyWrapper initialized with a default client.
        """
        return cls(boto3.client("polly"))

    # snippet-end:[python.example_code.polly.PollyWrapper.decl]

    def describe_voices(
        self,
        engine: Optional[str] = None,
        language_code: Optional[str] = None,
    ) -> list:
        """
        Returns the list of voices available for speech synthesis.

        :param engine: Filter by engine type (e.g., 'standard', 'neural').
        :param language_code: Filter by language code (e.g., 'en-US').
        :return: A list of voice objects.
        """
        try:
            kwargs = dict()
            if engine is not None:
                kwargs["Engine"] = engine
            if language_code is not None:
                kwargs["LanguageCode"] = language_code
            voices = list()
            next_token = None
            while True:
                if next_token is not None:
                    kwargs["NextToken"] = next_token
                response = self.polly_client.describe_voices(**kwargs)
                voices.extend(response.get("Voices", list()))
                next_token = response.get("NextToken", None)
                if next_token is None:
                    break
            logger.info("Got %s voices.", len(voices))
            return voices
        except ClientError as err:
            if err.response["Error"]["Code"] == "ServiceFailureException":
                logger.error(
                    "Service failure when describing voices: %s",
                    err.response["Error"]["Message"],
                )
            raise

    def put_lexicon(
        self,
        name: str,
        content: str,
        tags: Optional[dict] = None,
    ) -> None:
        """
        Stores a pronunciation lexicon. Optionally applies tags at creation time.

        :param name: The name of the lexicon. Must match [0-9A-Za-z]{1,20}.
        :param content: The PLS lexicon content in valid XML format.
        :param tags: Optional dict of tag key-value pairs to apply at creation.
        """
        try:
            kwargs = {"Name": name, "Content": content}
            if tags is not None:
                kwargs["Tags"] = tags
            self.polly_client.put_lexicon(**kwargs)
            logger.info("Created lexicon '%s'.", name)
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidLexiconException":
                logger.error(
                    "Invalid lexicon content for '%s': %s",
                    name,
                    err.response["Error"]["Message"],
                )
            raise

    def get_lexicon(self, name: str) -> dict:
        """
        Retrieves the content and attributes of a pronunciation lexicon.

        :param name: The name of the lexicon to retrieve.
        :return: A dict containing 'Lexicon' and 'LexiconAttributes'.
        """
        try:
            response = self.polly_client.get_lexicon(Name=name)
            logger.info("Retrieved lexicon '%s'.", name)
            return response
        except ClientError as err:
            if err.response["Error"]["Code"] == "LexiconNotFoundException":
                logger.error(
                    "Lexicon '%s' not found: %s",
                    name,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-start:[python.example_code.polly.ListTagsForResource]
    def list_tags_for_resource(self, resource_arn: str) -> dict:
        """
        Lists all tags associated with a Polly lexicon resource.

        :param resource_arn: The ARN of the Polly lexicon resource.
        :return: A dict of tag key-value pairs.
        """
        try:
            response = self.polly_client.list_tags_for_resource(
                ResourceArn=resource_arn
            )
            tags = response.get("Tags", dict())
            logger.info("Listed %s tags for resource '%s'.", len(tags), resource_arn)
            return tags
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Resource '%s' not found: %s",
                    resource_arn,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.polly.ListTagsForResource]

    # snippet-start:[python.example_code.polly.TagResource]
    def tag_resource(self, resource_arn: str, tags: dict) -> None:
        """
        Adds tags to a Polly lexicon resource identified by its ARN.

        :param resource_arn: The ARN of the Polly lexicon resource.
        :param tags: A dict of tag key-value pairs to add.
        """
        try:
            self.polly_client.tag_resource(ResourceArn=resource_arn, Tags=tags)
            logger.info("Added %s tag(s) to resource '%s'.", len(tags), resource_arn)
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Resource '%s' not found: %s",
                    resource_arn,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.polly.TagResource]

    # snippet-start:[python.example_code.polly.UntagResource]
    def untag_resource(self, resource_arn: str, tag_keys: list) -> None:
        """
        Removes tags from a Polly lexicon resource identified by its ARN.

        :param resource_arn: The ARN of the Polly lexicon resource.
        :param tag_keys: A list of tag keys to remove.
        """
        try:
            self.polly_client.untag_resource(ResourceArn=resource_arn, TagKeys=tag_keys)
            logger.info(
                "Removed %s tag(s) from resource '%s'.",
                len(tag_keys),
                resource_arn,
            )
        except ClientError as err:
            if err.response["Error"]["Code"] == "ResourceNotFoundException":
                logger.error(
                    "Resource '%s' not found: %s",
                    resource_arn,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.polly.UntagResource]

    def synthesize_speech(
        self,
        text: str,
        output_format: str,
        voice_id: str,
        engine: Optional[str] = None,
        lexicon_names: Optional[list] = None,
    ) -> dict:
        """
        Synthesizes UTF-8 input text into a stream of audio bytes.

        :param text: The input text to synthesize.
        :param output_format: Format for the audio stream (e.g., 'mp3').
        :param voice_id: Voice ID (e.g., 'Joanna', 'Matthew').
        :param engine: Engine type (e.g., 'standard', 'neural').
        :param lexicon_names: List of lexicon names to apply during synthesis.
        :return: A dict with 'AudioStream', 'ContentType', and 'RequestCharacters'.
        """
        try:
            kwargs = {
                "Text": text,
                "OutputFormat": output_format,
                "VoiceId": voice_id,
            }
            if engine is not None:
                kwargs["Engine"] = engine
            if lexicon_names is not None:
                kwargs["LexiconNames"] = lexicon_names
            response = self.polly_client.synthesize_speech(**kwargs)
            logger.info(
                "Synthesized speech: %s characters, content type %s.",
                response.get("RequestCharacters", 0),
                response.get("ContentType", "unknown"),
            )
            return response
        except ClientError as err:
            if err.response["Error"]["Code"] == "TextLengthExceededException":
                logger.error(
                    "Text too long for synthesis: %s",
                    err.response["Error"]["Message"],
                )
            raise

    def list_lexicons(self) -> list:
        """
        Returns a list of pronunciation lexicons stored in the region.
        Handles pagination if NextToken is present.

        :return: A list of lexicon description objects.
        """
        try:
            lexicons = list()
            next_token = None
            while True:
                kwargs = dict()
                if next_token is not None:
                    kwargs["NextToken"] = next_token
                response = self.polly_client.list_lexicons(**kwargs)
                lexicons.extend(response.get("Lexicons", list()))
                next_token = response.get("NextToken", None)
                if next_token is None:
                    break
            logger.info("Listed %s lexicons.", len(lexicons))
            return lexicons
        except ClientError as err:
            if err.response["Error"]["Code"] == "InvalidNextTokenException":
                logger.error(
                    "Invalid pagination token: %s",
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-start:[python.example_code.polly.DeleteLexicon]
    def delete_lexicon(self, name: str) -> None:
        """
        Deletes a pronunciation lexicon from the region.

        :param name: The name of the lexicon to delete.
        """
        try:
            self.polly_client.delete_lexicon(Name=name)
            logger.info("Deleted lexicon '%s'.", name)
        except ClientError as err:
            if err.response["Error"]["Code"] == "LexiconNotFoundException":
                logger.error(
                    "Lexicon '%s' not found: %s",
                    name,
                    err.response["Error"]["Message"],
                )
            raise

    # snippet-end:[python.example_code.polly.DeleteLexicon]
