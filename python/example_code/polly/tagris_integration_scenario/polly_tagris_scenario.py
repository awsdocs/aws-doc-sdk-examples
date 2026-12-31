# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Amazon Polly Tagris Integration Scenario
-----------------------------------------
This scenario demonstrates the full lifecycle of Amazon Polly's tagging
integration for lexicon resources:

1. Create a pronunciation lexicon with tags using PutLexicon.
2. Retrieve the lexicon ARN using GetLexicon.
3. List tags on the lexicon using ListTagsForResource.
4. Add additional tags using TagResource.
5. Verify tags after addition using ListTagsForResource.
6. Remove a tag using UntagResource.
7. Verify tags after removal using ListTagsForResource.
8. Synthesize speech using the tagged lexicon with SynthesizeSpeech.
9. List all lexicons in the region using ListLexicons.
10. Clean up by deleting the lexicon using DeleteLexicon.
"""

import logging
import os
import tempfile
import uuid
from typing import Optional

from botocore.exceptions import BotoCoreError, ClientError

from polly_tagging_wrapper import PollyWrapper

logger = logging.getLogger(__name__)

# PLS lexicon content that maps "W3C" to "World Wide Web Consortium"
LEXICON_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<lexicon version="1.0"
      xmlns="http://www.w3.org/2005/01/pronunciation-lexicon"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:schemaLocation="http://www.w3.org/2005/01/pronunciation-lexicon
        http://www.w3.org/TR/2007/CR-pronunciation-lexicon-20071212/pls.xsd"
      alphabet="ipa" xml:lang="en-US">
  <lexeme>
    <grapheme>W3C</grapheme>
    <alias>World Wide Web Consortium</alias>
  </lexeme>
</lexicon>"""

# Each run uses a unique lexicon name, so the example never overwrites or
# deletes a lexicon that it did not create. Lexicon names must match
# [0-9A-Za-z]{1,20}.
LEXICON_NAME_PREFIX = "TagDemo"
EXPECTED_INITIAL_TAGS = {"Environment": "Development", "Project": "PollyTagDemo"}
EXPECTED_ADDED_TAGS = {"Team": "TextToSpeech"}
EXPECTED_FINAL_TAGS = {"Environment": "Development", "Team": "TextToSpeech"}


def make_lexicon_name() -> str:
    """Returns a lexicon name that is unique to this run."""
    return f"{LEXICON_NAME_PREFIX}{uuid.uuid4().hex[:12]}"


# snippet-start:[python.example_code.polly.PollyTagrisScenario]
class PollyTagrisScenario:
    """Runs the Amazon Polly Tagris integration scenario."""

    def __init__(self, polly_wrapper: PollyWrapper):
        """
        :param polly_wrapper: An instance of PollyWrapper for Polly operations.
        """
        self.polly_wrapper = polly_wrapper
        self.lexicon_name = make_lexicon_name()
        self.lexicon_created = False
        self.lexicon_arn = None
        self.audio_path = None

    def run(self) -> None:
        """Runs all steps of the Tagris integration scenario."""
        print("-" * 68)
        print("Welcome to the Amazon Polly Tagris Integration Scenario!")
        print("-" * 68)

        try:
            self._step1_create_lexicon_with_tags()
            self._step2_get_lexicon_arn()
            self._step3_list_initial_tags()
            self._step4_add_tags()
            self._step5_verify_tags_after_addition()
            self._step6_remove_tag()
            self._step7_verify_tags_after_removal()
            self._step8_synthesize_speech()
            self._step9_list_all_lexicons()
        finally:
            cleanup_error = self._cleanup()
        if cleanup_error is not None:
            raise RuntimeError(
                f"Cleanup failed. Check whether lexicon '{self.lexicon_name}' still "
                f"exists, and delete it manually to avoid leaving it in your account."
            ) from cleanup_error

        print("-" * 68)
        print("Amazon Polly Tagris Integration Scenario complete!")
        print("-" * 68)

    @staticmethod
    def _verify_tags(actual: dict, expected: dict) -> None:
        """
        Checks that the tags on the lexicon exactly match the expected tags.

        :param actual: The tags returned by ListTagsForResource.
        :param expected: The tags that the lexicon should have.
        :raises RuntimeError: When the tags do not match.
        """
        if actual != expected:
            raise RuntimeError(
                f"Unexpected tags on the lexicon. Expected {expected}, "
                f"but found {actual}."
            )

    def _step1_create_lexicon_with_tags(self) -> None:
        """Step 1: Create a lexicon with tags using PutLexicon."""
        print("\nStep 1: Creating lexicon with tags...")
        tags = dict(EXPECTED_INITIAL_TAGS)
        self.polly_wrapper.put_lexicon(
            name=self.lexicon_name, content=LEXICON_CONTENT, tags=tags
        )
        self.lexicon_created = True
        print(f"  Created lexicon '{self.lexicon_name}' with tags:")
        for key, value in tags.items():
            print(f"    {key} = {value}")

    def _step2_get_lexicon_arn(self) -> None:
        """Step 2: Retrieve the lexicon ARN using GetLexicon."""
        print("\nStep 2: Retrieving lexicon details...")
        response = self.polly_wrapper.get_lexicon(self.lexicon_name)
        attributes = response.get("LexiconAttributes", dict())
        self.lexicon_arn = attributes.get("LexiconArn")
        if not self.lexicon_arn:
            raise RuntimeError(
                f"GetLexicon did not return an ARN for lexicon '{self.lexicon_name}'."
            )
        print(f"  Lexicon ARN: {self.lexicon_arn}")
        print(f"  Language:    {attributes.get('LanguageCode', 'N/A')}")
        print(f"  Alphabet:    {attributes.get('Alphabet', 'N/A')}")
        print(f"  Lexemes:     {attributes.get('LexemesCount', 0)}")
        print(f"  Size:        {attributes.get('Size', 0)} bytes")

    def _step3_list_initial_tags(self) -> None:
        """Step 3: List tags to verify creation-time tags."""
        print("\nStep 3: Listing tags on lexicon...")
        tags = self.polly_wrapper.list_tags_for_resource(self.lexicon_arn)
        print(f"  Found {len(tags)} tag(s):")
        for key, value in tags.items():
            print(f"    {key} = {value}")
        self._verify_tags(tags, EXPECTED_INITIAL_TAGS)
        print("  ✓ Both creation-time tags verified.")

    def _step4_add_tags(self) -> None:
        """Step 4: Add additional tags using TagResource."""
        print("\nStep 4: Adding 'Team' tag...")
        new_tags = dict(EXPECTED_ADDED_TAGS)
        self.polly_wrapper.tag_resource(self.lexicon_arn, new_tags)
        print("  Added tag: Team = TextToSpeech")

    def _step5_verify_tags_after_addition(self) -> None:
        """Step 5: Verify tags after addition."""
        print("\nStep 5: Verifying tags after addition...")
        tags = self.polly_wrapper.list_tags_for_resource(self.lexicon_arn)
        print(f"  Found {len(tags)} tag(s):")
        for key, value in tags.items():
            print(f"    {key} = {value}")
        self._verify_tags(tags, {**EXPECTED_INITIAL_TAGS, **EXPECTED_ADDED_TAGS})
        print("  ✓ New 'Team' tag verified.")

    def _step6_remove_tag(self) -> None:
        """Step 6: Remove a tag using UntagResource."""
        print("\nStep 6: Removing 'Project' tag...")
        self.polly_wrapper.untag_resource(self.lexicon_arn, ["Project"])
        print("  Removed tag: Project")

    def _step7_verify_tags_after_removal(self) -> None:
        """Step 7: Verify tags after removal."""
        print("\nStep 7: Verifying tags after removal...")
        tags = self.polly_wrapper.list_tags_for_resource(self.lexicon_arn)
        print(f"  Found {len(tags)} tag(s):")
        for key, value in tags.items():
            print(f"    {key} = {value}")
        self._verify_tags(tags, EXPECTED_FINAL_TAGS)
        print("  ✓ 'Project' removed; 'Environment' and 'Team' remain.")

    def _step8_synthesize_speech(self) -> None:
        """Step 8: Use the tagged lexicon for speech synthesis."""
        print("\nStep 8: Synthesizing speech with the tagged lexicon...")
        text = "The W3C maintains web standards."
        response = self.polly_wrapper.synthesize_speech(
            text=text,
            output_format="mp3",
            voice_id="Joanna",
            engine="neural",
            lexicon_names=[self.lexicon_name],
        )
        content_type = response.get("ContentType", "unknown")
        chars = response.get("RequestCharacters", 0)
        print(f"  Content type: {content_type}")
        print(f"  Characters synthesized: {chars}")

        # Save the audio to a temporary file, which cleanup removes.
        audio_stream = response.get("AudioStream", None)
        if audio_stream is not None:
            file_descriptor, self.audio_path = tempfile.mkstemp(
                prefix="polly_tagris_demo_", suffix=".mp3"
            )
            try:
                with os.fdopen(file_descriptor, "wb") as audio_file:
                    audio_file.write(audio_stream.read())
            finally:
                audio_stream.close()
            print(f"  Audio saved to '{self.audio_path}'.")

    def _step9_list_all_lexicons(self) -> None:
        """Step 9: List all lexicons in the region."""
        print("\nStep 9: Listing all lexicons in the region...")
        lexicons = self.polly_wrapper.list_lexicons()
        if not lexicons:
            print("  No lexicons found.")
        else:
            for lex in lexicons:
                name = lex.get("Name", "N/A")
                attrs = lex.get("Attributes", dict())
                arn = attrs.get("LexiconArn", "N/A")
                lang = attrs.get("LanguageCode", "N/A")
                modified = attrs.get("LastModified", "N/A")
                print(f"  {name}  ARN: {arn}  Language: {lang}  Modified: {modified}")

    def _cleanup(self) -> Optional[Exception]:
        """
        Cleans up by deleting the lexicon, but only if this run created it, and
        by removing the generated audio file. The audio file is removed even if
        the delete fails, including when the connection to Amazon Polly is lost.

        :return: The unexpected error from DeleteLexicon, or None.
        """
        print("\nCleanup: Deleting the demo lexicon...")
        cleanup_error = None
        try:
            if self.lexicon_created:
                try:
                    self.polly_wrapper.delete_lexicon(self.lexicon_name)
                    print(f"  Deleted lexicon '{self.lexicon_name}'.")
                except ClientError as err:
                    if err.response["Error"]["Code"] == "LexiconNotFoundException":
                        print(f"  Lexicon '{self.lexicon_name}' was already deleted.")
                    else:
                        cleanup_error = err
                except BotoCoreError as err:
                    # For example, EndpointConnectionError. The lexicon might
                    # or might not have been deleted.
                    cleanup_error = err
                if cleanup_error is not None:
                    logger.error(
                        "Couldn't confirm that lexicon '%s' was deleted. Check "
                        "whether it still exists and delete it manually: %s",
                        self.lexicon_name,
                        cleanup_error,
                    )
            else:
                print("  No lexicon was created, so there is nothing to delete.")
        finally:
            if self.audio_path is not None and os.path.exists(self.audio_path):
                os.remove(self.audio_path)
        return cleanup_error


# snippet-end:[python.example_code.polly.PollyTagrisScenario]


def main() -> None:
    """Entry point for the Polly Tagris integration scenario."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    wrapper = PollyWrapper.from_client()
    scenario = PollyTagrisScenario(wrapper)
    scenario.run()


if __name__ == "__main__":
    main()
