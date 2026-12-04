#!/usr/bin/env python3

# Allow direct execution
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from unittest.mock import patch

from test.helper import FakeYDL
from yt_dlp.extractor import YoutubeIE
from yt_dlp.extractor.youtube._base import YoutubeBaseInfoExtractor
from yt_dlp.utils import ExtractorError


class TestYoutubeMisc(unittest.TestCase):
    def test_youtube_extract(self):
        assertExtractId = lambda url, video_id: self.assertEqual(YoutubeIE.extract_id(url), video_id)
        assertExtractId('http://www.youtube.com/watch?&v=BaW_jenozKc', 'BaW_jenozKc')
        assertExtractId('https://www.youtube.com/watch?&v=BaW_jenozKc', 'BaW_jenozKc')
        assertExtractId('https://www.youtube.com/watch?feature=player_embedded&v=BaW_jenozKc', 'BaW_jenozKc')
        assertExtractId('https://www.youtube.com/watch_popup?v=BaW_jenozKc', 'BaW_jenozKc')
        assertExtractId('http://www.youtube.com/watch?v=BaW_jenozKcsharePLED17F32AD9753930', 'BaW_jenozKc')
        assertExtractId('BaW_jenozKc', 'BaW_jenozKc')

    def test_extract_relative_time(self):
        ert = YoutubeBaseInfoExtractor.extract_relative_time

        # Abbreviated forms must equal their long-form equivalents.
        self.assertEqual(ert('5d ago'), ert('5 days ago'))
        self.assertEqual(ert('1mo ago'), ert('1 month ago'))
        self.assertEqual(ert('2mo ago'), ert('2 months ago'))
        self.assertEqual(ert('1y ago'), ert('1 year ago'))
        self.assertEqual(ert('1yr ago'), ert('1 year ago'))
        self.assertEqual(ert('3w ago'), ert('3 weeks ago'))
        self.assertEqual(ert('3wk ago'), ert('3 weeks ago'))

        self.assertIsNotNone(ert('30s ago'))
        self.assertIsNotNone(ert('30sec ago'))
        self.assertIsNotNone(ert('10min ago'))
        self.assertIsNotNone(ert('5h ago'))
        self.assertIsNotNone(ert('5hr ago'))

        self.assertIsNotNone(ert('today'))
        self.assertIsNotNone(ert('yesterday'))
        self.assertIsNotNone(ert('now'))

        self.assertEqual(ert('5 days ago'), ert('5 day ago'))

        self.assertIsNotNone(ert('streamed 6 days ago'))
        self.assertIsNotNone(ert('5 seconds ago (edited)'))
        self.assertIsNotNone(ert('updated today'))
        self.assertIsNotNone(ert('8 yr ago'))

        self.assertIsNone(ert('not a date string'))
        self.assertIsNone(ert(''))

        # Small safety check to prevent "drift".
        for unit in YoutubeBaseInfoExtractor._RELATIVE_TIME_UNIT_MAP:
            self.assertIsNotNone(ert(f'1 {unit} ago'), f'unit {unit!r} did not parse')


class TestYoutubeRejectLive(unittest.TestCase):
    def _list_formats(self, video_details, reject_live):
        params = {'extractor_args': {'youtube': {'reject_live': ['true']}}} if reject_live else {}
        ie = YoutubeIE(FakeYDL(params))
        with patch.object(ie, '_extract_formats_and_subtitles', return_value=iter([{}])) as extract:
            try:
                return ie._list_formats('xxxxxxxxxxx', [], [video_details], [], None)[1]
            finally:
                self.extract_called = extract.called

    def test_rejects_live_before_formats(self):
        with self.assertRaisesRegex(ExtractorError, 'Live streams are not supported') as cm:
            self._list_formats({'isLive': True}, reject_live=True)
        self.assertTrue(cm.exception.expected)
        self.assertFalse(self.extract_called)

    def test_live_allowed_by_default(self):
        self.assertEqual(self._list_formats({'isLive': True}, reject_live=False), 'is_live')
        self.assertTrue(self.extract_called)

    def test_non_live_statuses_unaffected(self):
        for details, status in (
            ({'isUpcoming': True}, 'is_upcoming'),
            ({'isPostLiveDvr': True}, 'post_live'),
            ({'isLive': False, 'isLiveContent': True}, 'was_live'),
            ({'isLive': False, 'isLiveContent': False}, 'not_live'),
        ):
            self.assertEqual(self._list_formats(details, reject_live=True), status)
            self.assertTrue(self.extract_called)


if __name__ == '__main__':
    unittest.main()
