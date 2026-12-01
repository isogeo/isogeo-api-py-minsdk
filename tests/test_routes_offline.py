# -*- coding: UTF-8 -*-
#! python3  # noqa E265

"""Offline tests of the API routes, with a mocked API client (no API call).

    :Example:

    .. code-block:: python

        # for whole test
        python -m unittest tests.test_routes_offline
        # for specific test
        python -m unittest tests.test_routes_offline.TestMetadataUpdate
"""

# #############################################################################
# ########## Libraries #############
# ##################################

# standard library
import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock
from uuid import uuid4

# module target
from isogeo_pysdk.api.routes_metadata import ApiMetadata
from isogeo_pysdk.models import Metadata


# #############################################################################
# ######## Helpers #################
# ##################################


def mock_response(json_body=None, status_code: int = 200) -> MagicMock:
    """Build a fake requests.Response."""
    response = MagicMock(status_code=status_code)
    response.json.return_value = json_body if json_body is not None else {}
    return response


def mock_api_client() -> MagicMock:
    """Build a fake Isogeo client with a token still valid (no refresh by the decorator)."""
    api_client = MagicMock()
    api_client.token = {"expires_at": (datetime.utcnow() + timedelta(hours=1)).timestamp()}
    return api_client


# #############################################################################
# ########## Classes ###############
# ##################################


class TestMetadataUpdate(unittest.TestCase):
    """ApiMetadata.update must not erase the attributes which are not set (#359)."""

    def setUp(self):
        self.api_client = mock_api_client()
        self.md_id = uuid4().hex
        self.api_client.request.return_value = mock_response({"_id": self.md_id, "type": "vectorDataset"})
        self.api_metadata = ApiMetadata(self.api_client)

    def sent(self) -> tuple:
        """Returns the HTTP method and the JSON body of the last request."""
        call_kwargs = self.api_client.request.call_args.kwargs
        return call_kwargs.get("method"), call_kwargs.get("json")

    def test_patch_sends_only_set_attributes(self):
        md = Metadata(_id=self.md_id, type="vectorDataset", title="New title", editionProfile="manual")
        self.api_metadata.update(md)
        method, payload = self.sent()
        self.assertEqual(method, "PATCH")
        self.assertEqual(payload, {"editionProfile": "manual", "title": "New title", "type": "vectorDataset"})

    def test_patch_keeps_falsy_values(self):
        md = Metadata(_id=self.md_id, type="vectorDataset", editionProfile="manual", series=False, features=0)
        self.api_metadata.update(md)
        payload = self.sent()[1]
        self.assertIs(payload.get("series"), False)
        self.assertEqual(payload.get("features"), 0)

    def test_patch_fields_to_clear(self):
        md = Metadata(_id=self.md_id, type="vectorDataset", title="Title", editionProfile="manual", scale=1000)
        self.api_metadata.update(md, lang="en", fields_to_clear=("title", "abstract", "scale"))
        payload = self.sent()[1]
        for field in ("title", "abstract", "scale"):
            self.assertIn(field, payload)
            self.assertIsNone(payload.get(field))

    def test_put_sends_all_attributes(self):
        md = Metadata(_id=self.md_id, type="service", title="Service", editionProfile="manual")
        self.api_metadata.update(md)
        method, payload = self.sent()
        self.assertEqual(method, "PUT")
        self.assertEqual(set(payload), set(Metadata.ATTR_CREA))

    def test_unknown_field_to_clear(self):
        md = Metadata(_id=self.md_id, type="vectorDataset", editionProfile="manual")
        with self.assertRaises(ValueError):
            self.api_metadata.update(md, fields_to_clear=("notAField",))
        self.api_client.request.assert_not_called()


# ##############################################################################
# ##### Stand alone program ########
# ##################################
if __name__ == "__main__":
    unittest.main()
