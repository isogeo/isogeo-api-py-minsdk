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
from isogeo_pysdk.api.routes_share import ApiShare
from isogeo_pysdk.models import Metadata, Share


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


class TestShareCreate(unittest.TestCase):
    """ApiShare.create with check_exists must list the shares of the right workgroup (#357)."""

    def setUp(self):
        self.api_client = mock_api_client()
        # shares accessible by the application, as cached by connect() in group mode
        self.api_client._shares = [{"_id": uuid4().hex, "name": "app share"}]
        self.api_client._wg_shares = {}
        self.wg1, self.wg2 = uuid4().hex, uuid4().hex
        self.existing_id = uuid4().hex
        self.api_client.get.return_value = mock_response([{"_id": self.existing_id, "name": "existing"}])
        self.new_id = uuid4().hex
        self.api_client.post.return_value = mock_response({"_id": self.new_id, "name": "new share"})
        self.api_share = ApiShare(self.api_client)

    def test_create_new_share(self):
        new_share = self.api_share.create(self.wg1, Share(name="new share", type="application"), check_exists=1)
        self.assertIsInstance(new_share, Share)
        self.assertEqual(self.api_client._wg_shares, {self.wg1: {"existing": self.existing_id, "new share": self.new_id}})

    def test_create_existing_share(self):
        self.assertFalse(self.api_share.create(self.wg1, Share(name="existing", type="application"), check_exists=1))
        self.api_client.post.assert_not_called()

    def test_check_is_scoped_to_the_workgroup(self):
        self.api_share.create(self.wg1, Share(name="new share", type="application"), check_exists=1)
        self.api_client.get.return_value = mock_response([])
        self.assertIsInstance(self.api_share.create(self.wg2, Share(name="existing", type="application")), Share)
        self.assertEqual(self.api_client.get.call_count, 2)


# ##############################################################################
# ##### Stand alone program ########
# ##################################
if __name__ == "__main__":
    unittest.main()
