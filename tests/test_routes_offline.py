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
from unittest.mock import MagicMock, patch
from uuid import uuid4

# module target
from isogeo_pysdk.api.routes_catalog import ApiCatalog
from isogeo_pysdk.api.routes_contact import ApiContact
from isogeo_pysdk.api.routes_datasource import ApiDatasource
from isogeo_pysdk.api.routes_event import ApiEvent
from isogeo_pysdk.api.routes_feature_attributes import ApiFeatureAttribute
from isogeo_pysdk.api.routes_license import ApiLicense
from isogeo_pysdk.api.routes_metadata import ApiMetadata
from isogeo_pysdk.api.routes_metadata_bulk import ApiBulk
from isogeo_pysdk.api.routes_service import ApiService
from isogeo_pysdk.api.routes_share import ApiShare
from isogeo_pysdk.api.routes_specification import ApiSpecification
from isogeo_pysdk.models import Catalog, Contact, Datasource, Event, Keyword, License, Metadata, Share, Specification
from isogeo_pysdk.workgroup_cache import wg_cache_fill, wg_cache_rename, wg_cache_set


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


class TestWorkgroupCaches(unittest.TestCase):
    """check_exists caches must be scoped to a workgroup (#358)."""

    def setUp(self):
        self.api_client = mock_api_client()
        for cache in ("_wg_catalogs_names", "_wg_contacts_emails", "_wg_contacts_names"):
            setattr(self.api_client, cache, {})
        self.wg1, self.wg2 = uuid4().hex, uuid4().hex
        self.wg1_object_id = uuid4().hex
        self.new_id = uuid4().hex

    def test_helpers(self):
        cache = {}
        # no partial cache before a listing
        wg_cache_set(cache, self.wg1, "a", self.wg1_object_id)
        self.assertEqual(cache, {})
        wg_cache_fill(cache, self.wg1, [{"_id": self.wg1_object_id, "name": "a"}])
        # renaming replaces the previous key
        wg_cache_set(cache, self.wg1, "b", self.wg1_object_id)
        self.assertEqual(cache, {self.wg1: {"b": self.wg1_object_id}})

    def test_contact_check_is_scoped_to_the_workgroup(self):
        api_contact = ApiContact(self.api_client)
        self.api_client.get.return_value = mock_response([{"_id": self.wg1_object_id, "name": "X", "email": "x@x.fr"}])
        api_contact.listing(self.wg1)
        # the contact X of the workgroup 1 must not be returned for the workgroup 2
        self.api_client.get.return_value = mock_response([])
        self.api_client.post.return_value = mock_response({"_id": self.new_id, "name": "X", "email": "x@x.fr"})
        new_contact = api_contact.create(self.wg2, Contact(name="X"), check_exists=1)
        self.assertEqual(new_contact._id, self.new_id)
        self.assertEqual(self.api_client._wg_contacts_names, {self.wg1: {"X": self.wg1_object_id}, self.wg2: {"X": self.new_id}})

    def test_catalog_check_is_scoped_to_the_workgroup(self):
        api_catalog = ApiCatalog(self.api_client)
        self.api_client.get.return_value = mock_response([{"_id": self.wg1_object_id, "name": "X"}])
        api_catalog.listing(self.wg1)
        self.assertFalse(api_catalog.create(self.wg1, Catalog(name="X"), check_exists=1))
        self.api_client.get.return_value = mock_response([])
        self.api_client.post.return_value = mock_response({"_id": self.new_id, "name": "X", "$scan": False})
        self.assertIsInstance(api_catalog.create(self.wg2, Catalog(name="X"), check_exists=1), Catalog)


class TestWorkgroupCachesUpdate(unittest.TestCase):
    """An update renames the object in every workgroup cache holding it."""

    def setUp(self):
        self.api_client = mock_api_client()
        self.wg1, self.wg2, self.wg3 = uuid4().hex, uuid4().hex, uuid4().hex
        self.object_id = uuid4().hex
        self.other_id = uuid4().hex
        # shared object listed by two workgroups, unknown from the third one
        self.cache = {
            self.wg1: {"old": self.object_id, "other": self.other_id},
            self.wg2: {"old": self.object_id},
            self.wg3: {"other": self.other_id},
        }
        self.expected = {
            self.wg1: {"new": self.object_id, "other": self.other_id},
            self.wg2: {"new": self.object_id},
            self.wg3: {"other": self.other_id},
        }

    def test_helper(self):
        wg_cache_rename(self.cache, "new", self.object_id)
        self.assertEqual(self.cache, self.expected)

    def test_license(self):
        self.api_client._wg_licenses_names = self.cache
        self.api_client.put.return_value = mock_response({"_id": self.object_id, "name": "new"})
        ApiLicense(self.api_client).update(License(_id=self.object_id, name="new", owner={"_id": self.wg1}))
        self.assertEqual(self.api_client._wg_licenses_names, self.expected)

    def test_specification(self):
        self.api_client._wg_specifications_names = self.cache
        self.api_client.put.return_value = mock_response({"_id": self.object_id, "name": "new"})
        ApiSpecification(self.api_client).update(Specification(_id=self.object_id, name="new", owner={"_id": self.wg1}))
        self.assertEqual(self.api_client._wg_specifications_names, self.expected)

    def test_contact(self):
        self.api_client._wg_contacts_names = self.cache
        self.api_client._wg_contacts_emails = {self.wg1: {"old@x.fr": self.object_id}}
        self.api_client.put.return_value = mock_response({"_id": self.object_id, "name": "new", "email": "new@x.fr"})
        ApiContact(self.api_client).update(Contact(_id=self.object_id, name="new", owner={"_id": self.wg1}))
        self.assertEqual(self.api_client._wg_contacts_names, self.expected)
        self.assertEqual(self.api_client._wg_contacts_emails, {self.wg1: {"new@x.fr": self.object_id}})

    def test_catalog(self):
        self.api_client._wg_catalogs_names = self.cache
        self.api_client.put.return_value = mock_response({"_id": self.object_id, "name": "new", "$scan": False})
        ApiCatalog(self.api_client).update(Catalog(_id=self.object_id, name="new", owner={"_id": self.wg1}))
        self.assertEqual(self.api_client._wg_catalogs_names, self.expected)

    def test_share_without_creator(self):
        """The share route does not need the owner workgroup: the cache used to be left unchanged when the API did not return it."""
        self.api_client._wg_shares = self.cache
        self.api_client.put.return_value = mock_response({"_id": self.object_id, "name": "new"})
        ApiShare(self.api_client).update(Share(_id=self.object_id, name="new", type="application"))
        self.assertEqual(self.api_client._wg_shares, self.expected)

    def test_datasource(self):
        self.api_client._wg_datasources_names = self.cache
        self.api_client._wg_datasources_urls = {self.wg1: {"https://old.fr": self.object_id}}
        self.api_client.put.return_value = mock_response({"_id": self.object_id, "name": "new", "location": "https://new.fr"})
        ApiDatasource(self.api_client).update(self.wg1, Datasource(_id=self.object_id, name="new", location="https://new.fr"))
        self.assertEqual(self.api_client._wg_datasources_names, self.expected)
        self.assertEqual(self.api_client._wg_datasources_urls, {self.wg1: {"https://new.fr": self.object_id}})


@patch("isogeo_pysdk.api.routes_service.requests.request")
class TestServiceCreate(unittest.TestCase):
    """ApiService.create must use the client network settings and trigger the layers autofill with a PATCH (#349)."""

    def setUp(self):
        self.api_client = mock_api_client()
        self.api_client._formats_geo = [{"code": "wms", "type": "service"}]
        self.api_client.search.return_value = MagicMock(results=[])
        self.md_id = uuid4().hex
        self.api_client.metadata.create.return_value = Metadata(_id=self.md_id, title="Service", type="service")
        self.api_client.patch.return_value = mock_response({"_id": self.md_id})
        self.api_service = ApiService(self.api_client)
        self.wg_id = uuid4().hex
        self.url = "https://example.org/geoserver/ows?service=wms&request=GetCapabilities"

    def test_availability_check_uses_client_settings(self, mock_request):
        mock_request.return_value = mock_response()
        self.api_service.create(self.wg_id, self.url, service_title="Service")
        call_kwargs = mock_request.call_args.kwargs
        self.assertIs(call_kwargs.get("proxies"), self.api_client.proxies)
        self.assertIs(call_kwargs.get("verify"), self.api_client.ssl)
        self.assertIs(call_kwargs.get("timeout"), self.api_client.timeout)

    def test_ignore_availability_skips_the_check(self, mock_request):
        self.api_service.create(self.wg_id, self.url, service_title="Service", ignore_availability=1)
        mock_request.assert_not_called()

    def test_layers_autofill_uses_patch(self, mock_request):
        mock_request.return_value = mock_response()
        self.api_service.create(self.wg_id, self.url, service_title="Service")
        self.assertEqual(self.api_client.patch.call_args.kwargs.get("json"), {"title": "Service"})
        self.api_client.metadata.update.assert_not_called()


class TestBulk(unittest.TestCase):
    """ApiBulk must convert every Metadata into its UUID and never replay requests (#360)."""

    def setUp(self):
        self.api_client = mock_api_client()
        self.api_bulk = ApiBulk(self.api_client)
        self.keyword = Keyword(_id=uuid4().hex, text="test")

    def test_prepare_converts_all_metadatas(self):
        md_ids = [uuid4().hex for _ in range(4)]
        prepared = self.api_bulk.prepare(
            metadatas=[Metadata(_id=md_id) for md_id in md_ids] + ["not an uuid"],
            action="add",
            target="keywords",
            models=(self.keyword,),
        )
        self.assertEqual(prepared.query, {"ids": md_ids})

    def test_bulk_data_is_not_shared(self):
        self.api_bulk.prepare(metadatas=(uuid4().hex,), action="add", target="keywords", models=(self.keyword,))
        self.assertEqual(ApiBulk(mock_api_client()).BULK_DATA, [])

    def test_bulk_data_is_emptied_after_a_failure(self):
        self.api_bulk.prepare(metadatas=(uuid4().hex,), action="add", target="keywords", models=(self.keyword,))
        self.api_client.post.return_value = mock_response({"message": "error"}, status_code=500)
        self.assertEqual(self.api_bulk.send(), (False, 500))
        self.assertEqual(self.api_bulk.BULK_DATA, [])


class TestEventCreate(unittest.TestCase):
    """ApiEvent.create must accept API dates and return the existing creation event (#342)."""

    def setUp(self):
        self.api_client = mock_api_client()
        self.md = Metadata(_id=uuid4().hex)
        self.existing_id = uuid4().hex
        self.api_client.metadata.get.return_value = Metadata(
            _id=self.md._id, events=[{"_id": self.existing_id, "kind": "creation", "date": "2019-08-09T00:00:00+00:00"}]
        )
        self.api_event = ApiEvent(self.api_client)

    def test_existing_creation_event_is_returned(self):
        existing = self.api_event.create(self.md, Event(kind="creation", date="2020-01-01T00:00:00+00:00"))
        self.assertIsInstance(existing, Event)
        self.assertEqual(existing._id, self.existing_id)
        self.assertEqual(existing.parent_resource, self.md._id)
        self.api_client.post.assert_not_called()


class TestFeatureAttributesImport(unittest.TestCase):
    """ApiFeatureAttribute.import_from_dataset with a source without feature attributes (#354)."""

    def setUp(self):
        self.api_client = mock_api_client()
        self.api_client.get.return_value = mock_response([])
        self.api_attributes = ApiFeatureAttribute(self.api_client)
        self.md_src = Metadata(_id=uuid4().hex, type="vectorDataset")
        self.md_dst = Metadata(_id=uuid4().hex, type="vectorDataset")

    def test_empty_source(self):
        self.assertFalse(self.api_attributes.import_from_dataset(self.md_src, self.md_dst, "update_or_add"))
        self.assertEqual(self.api_client.get.call_count, 1)

    def test_incorrect_mode(self):
        with self.assertRaises(ValueError):
            self.api_attributes.import_from_dataset(self.md_src, self.md_dst, "replace")


# ##############################################################################
# ##### Stand alone program ########
# ##################################
if __name__ == "__main__":
    unittest.main()
