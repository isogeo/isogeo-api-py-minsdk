# -*- coding: UTF-8 -*-
#! python3  # noqa E265

"""Usage from the repo root folder:

    .. code-block:: python

        # for whole test
        python -m unittest tests.test_feature_attributes
        # for specific
        python -m unittest tests.test_feature_attributes.TestFeatureAttributes.test_featureAttributes_create_complete

"""

# #############################################################################
# ########## Libraries #############
# ##################################

# Standard library
import logging
import urllib3
import unittest
from os import environ
from pathlib import Path
from socket import gethostname
from sys import _getframe, exit
from time import gmtime, sleep, strftime

# 3rd party
from dotenv import load_dotenv


# module target
from isogeo_pysdk import Isogeo, FeatureAttribute, Metadata


# #############################################################################
# ######## Globals #################
# ##################################


if Path("dev.env").exists():
    load_dotenv("dev.env", override=True)

# host machine name - used as discriminator
hostname = gethostname()

# API access
VECTOR_METADATA_TEST_FIXTURE_UUID = environ.get("ISOGEO_FIXTURES_METADATA_VECTOR")
DTNG_METADATA_TEST_FIXTURE_UUID = environ.get("ISOGEO_FIXTURES_METADATA_DTNG")
WORKGROUP_TEST_FIXTURE_UUID = environ.get("ISOGEO_WORKGROUP_TEST_UUID")

# #############################################################################
# ########## Helpers ###############
# ##################################


def get_test_marker():
    """Returns the function name."""
    return "TEST_PySDK - FeatureAttributes {}".format(_getframe(1).f_code.co_name)


# #############################################################################
# ########## Classes ###############
# ##################################


class TestFeatureAttributes(unittest.TestCase):
    """Test FeatureAttribute model of Isogeo API."""

    # -- Standard methods --------------------------------------------------------
    @classmethod
    def setUpClass(cls):
        """Executed when module is loaded before any test."""
        # checks
        if not environ.get("ISOGEO_API_USER_LEGACY_CLIENT_ID") or not environ.get(
            "ISOGEO_API_USER_LEGACY_CLIENT_SECRET"
        ):
            logging.critical("No API credentials set as env variables.")
            exit()
        else:
            pass

        # ignore warnings related to the QA self-signed cert
        if environ.get("ISOGEO_PLATFORM").lower() in ["qa", "custom"]:
            urllib3.disable_warnings()

        # API connection
        if environ.get("ISOGEO_PLATFORM").lower() == "custom":
            isogeo_urls = {
                "api_url": environ.get("ISOGEO_API_URL")
            }
            cls.isogeo = Isogeo(
                client_id=environ.get("ISOGEO_API_USER_LEGACY_CLIENT_ID"),
                client_secret=environ.get("ISOGEO_API_USER_LEGACY_CLIENT_SECRET"),
                auth_mode="user_legacy",
                auto_refresh_url="{}/oauth/token".format(environ.get("ISOGEO_ID_URL")),
                platform=environ.get("ISOGEO_PLATFORM").lower(),
                isogeo_urls=isogeo_urls
            )
        else:
            cls.isogeo = Isogeo(
                auth_mode="user_legacy",
                client_id=environ.get("ISOGEO_API_USER_LEGACY_CLIENT_ID"),
                client_secret=environ.get("ISOGEO_API_USER_LEGACY_CLIENT_SECRET"),
                auto_refresh_url="{}/oauth/token".format(environ.get("ISOGEO_ID_URL")),
                platform=environ.get("ISOGEO_PLATFORM", "qa"),
            )
        # getting a token
        cls.isogeo.connect(
            username=environ.get("ISOGEO_USER_NAME"),
            password=environ.get("ISOGEO_USER_PASSWORD"),
        )

        # class vars and attributes
        cls.li_fixtures_to_delete = []

        md = Metadata(title=get_test_marker(), type="vectorDataset")
        cls.vector_metadata_fixture_created = cls.isogeo.metadata.create(
            WORKGROUP_TEST_FIXTURE_UUID, metadata=md
        )
        md = Metadata(title=get_test_marker(), type="noGeoDataset")
        cls.dtng_metadata_fixture_created = cls.isogeo.metadata.create(
            WORKGROUP_TEST_FIXTURE_UUID, metadata=md
        )
        cls.vector_metadata_fixture_existing = cls.isogeo.metadata.get(
            metadata_id=VECTOR_METADATA_TEST_FIXTURE_UUID
        )
        cls.dtng_metadata_fixture_existing = cls.isogeo.metadata.get(
            metadata_id=DTNG_METADATA_TEST_FIXTURE_UUID
        )

    def setUp(self):
        """Executed before each test."""
        # tests stuff
        self.discriminator = "{}_{}".format(
            hostname, strftime("%Y-%m-%d_%H%M%S", gmtime())
        )

    def tearDown(self):
        """Executed after each test."""
        sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        """Executed after the last test."""
        # clean created metadata
        cls.isogeo.metadata.delete(cls.vector_metadata_fixture_created._id)
        cls.isogeo.metadata.delete(cls.dtng_metadata_fixture_created._id)
        # clean created attributes
        if len(cls.li_fixtures_to_delete):
            for i in cls.li_fixtures_to_delete:
                cls.isogeo.metadata.attributes.delete(attribute=i)
        # close sessions
        cls.isogeo.close()

    # -- TESTS ---------------------------------------------------------
    # -- POST --
    def test_featureAttributes_create_complete(self):
        """POST :resources/{metadata_uuid}/featureAttributes/}"""
        # create local object
        local_obj = FeatureAttribute(
            name="{} - {}".format(get_test_marker(), self.discriminator),
            alias="I'm the nickname",
            comment="I'm the nickname from database",
            dataType="varchar",
            description="Testing feature attribute creation:\n\n* with markdown\n* included"
            "\n\n[see the issue 129](https://github.com/isogeo/isogeo-api-py-minsdk/issues/129)",
            isNullable=True,
            language="es",
            length=50,
            precision=10,
            scale=5,
        )

        # create it online
        online_obj = self.isogeo.metadata.attributes.create(
            metadata=self.vector_metadata_fixture_existing, attribute=local_obj
        )
        online_obj = self.isogeo.metadata.attributes.create(
            metadata=self.dtng_metadata_fixture_existing, attribute=local_obj
        )

        # check
        self.assertIsInstance(online_obj, FeatureAttribute)

        # add to delete later
        self.li_fixtures_to_delete.append(online_obj)

    def test_featureAttributes_create_conflict(self):
        """Create an attribute fails if an attribute with the same name already exists \
            (= 409). POST :resources/{metadata_uuid}/featureAttributes/}
        """
        attr_name = "{} - {}".format(get_test_marker(), self.discriminator)
        # create local object
        local_obj = FeatureAttribute(name=attr_name, dataType="numeric")

        # create it online
        online_obj = self.isogeo.metadata.attributes.create(
            metadata=self.vector_metadata_fixture_existing, attribute=local_obj
        )
        online_obj = self.isogeo.metadata.attributes.create(
            metadata=self.dtng_metadata_fixture_existing, attribute=local_obj
        )

        # check
        self.assertIsInstance(online_obj, FeatureAttribute)  # should have worked

        # should fail
        failed_creation = self.isogeo.metadata.attributes.create(
            metadata=self.vector_metadata_fixture_existing, attribute=local_obj
        )
        failed_creation = self.isogeo.metadata.attributes.create(
            metadata=self.dtng_metadata_fixture_existing, attribute=local_obj
        )

        # check
        self.assertFalse(failed_creation[0])
        self.assertEqual(failed_creation[1], 409)

        # add to delete later
        self.li_fixtures_to_delete.append(online_obj)

    def test_featureAttributes_create_missing_attribute(self):
        """Create an attribute fails if attribute doesn't have name. \
            (= 500). POST :resources/{metadata_uuid}/featureAttributes/}
        """
        # check if valuerror is raised
        with self.assertRaises(ValueError):
            # create local object
            local_obj = FeatureAttribute(
                dataType="numeric",
                description="Attribute without name can't be created.",
            )

            # create it online
            self.isogeo.metadata.attributes.create(
                metadata=self.vector_metadata_fixture_existing, attribute=local_obj
            )
            # create it online
            self.isogeo.metadata.attributes.create(
                metadata=self.dtng_metadata_fixture_existing, attribute=local_obj
            )

    def test_feature_attributes_import_from_empty_dataset(self):
        """import_from_dataset - nothing is imported from a metadata without feature attributes (#354)"""
        md_source = self.isogeo.metadata.create(
            WORKGROUP_TEST_FIXTURE_UUID,
            metadata=Metadata(title="{} - source".format(get_test_marker()), type="vectorDataset"),
        )
        md_dest = self.isogeo.metadata.create(
            WORKGROUP_TEST_FIXTURE_UUID,
            metadata=Metadata(title="{} - destination".format(get_test_marker()), type="vectorDataset"),
        )
        try:
            self.assertFalse(self.isogeo.metadata.attributes.import_from_dataset(md_source, md_dest, mode="update_or_add"))
            self.assertEqual(self.isogeo.metadata.attributes.listing(md_dest), [])
            # an incorrect mode is rejected before any request
            with self.assertRaises(ValueError):
                self.isogeo.metadata.attributes.import_from_dataset(md_source, md_dest, mode="replace")
        finally:
            self.isogeo.metadata.delete(md_source._id)
            self.isogeo.metadata.delete(md_dest._id)

    # -- GET --
    def test_featureAttributes_listing(self):
        """GET :resources/{metadata_uuid}/featureAttributes/}"""
        # retrieve workgroup featureAttributes
        md_featureAttributes = self.isogeo.metadata.attributes.listing(
            self.vector_metadata_fixture_existing
        )
        md_featureAttributes = self.isogeo.metadata.attributes.listing(
            self.dtng_metadata_fixture_existing
        )
        # parse and test object loader
        for i in md_featureAttributes:
            # load it
            attribute = FeatureAttribute(**i)
            # tests attributes structure
            self.assertTrue(hasattr(attribute, "_id"))
            self.assertTrue(hasattr(attribute, "alias"))
            self.assertTrue(hasattr(attribute, "comment"))
            self.assertTrue(hasattr(attribute, "dataType"))
            self.assertTrue(hasattr(attribute, "description"))
            self.assertTrue(hasattr(attribute, "language"))
            self.assertTrue(hasattr(attribute, "length"))
            self.assertTrue(hasattr(attribute, "name"))
            self.assertTrue(hasattr(attribute, "precision"))
            self.assertTrue(hasattr(attribute, "scale"))
            self.assertTrue(hasattr(attribute, "parent_resource"))
            # tests attributes value
            self.assertEqual(attribute._id, i.get("_id"))
            self.assertEqual(attribute.alias, i.get("alias"))
            self.assertEqual(attribute.comment, i.get("comment"))
            self.assertEqual(attribute.dataType, i.get("dataType"))
            self.assertEqual(attribute.description, i.get("description"))
            self.assertEqual(attribute.name, i.get("name"))
            self.assertEqual(attribute.parent_resource, i.get("parent_resource"))

    # -- SPECIAL ---------
    def test_featureAttributes_import_create_listing_source_featureAttributes(self):
        """Import feature-attributes from a metadata to another one.
        """
        # basic usage - FROM a metadata with feature-attributes TO one without
        vector_metadata_fixture_existing_attributes = self.isogeo.metadata.attributes.listing(
            self.vector_metadata_fixture_existing
        )
        self.isogeo.metadata.attributes.import_from_dataset(
            metadata_source=self.vector_metadata_fixture_existing,
            metadata_dest=self.vector_metadata_fixture_created,
            mode="add",
        )
        vector_metadata_fixture_created_attributes = self.isogeo.metadata.attributes.listing(
            self.vector_metadata_fixture_created
        )
        for fAttr_created in vector_metadata_fixture_created_attributes:
            for key in fAttr_created:
                if key != "_id":
                    self.assertTrue(
                        any(
                            fAttr_existing.get(key) == fAttr_created.get(key) for fAttr_existing in vector_metadata_fixture_existing_attributes
                        )
                    )
                else:
                    pass
        dtng_metadata_fixture_existing_attributes = self.isogeo.metadata.attributes.listing(
            self.dtng_metadata_fixture_existing
        )
        self.isogeo.metadata.attributes.import_from_dataset(
            metadata_source=self.dtng_metadata_fixture_existing,
            metadata_dest=self.dtng_metadata_fixture_created,
            mode="add",
        )
        dtng_metadata_fixture_created_attributes = self.isogeo.metadata.attributes.listing(
            self.dtng_metadata_fixture_created
        )
        for fAttr_created in dtng_metadata_fixture_created_attributes:
            for key in fAttr_created:
                if key != "_id":
                    self.assertTrue(
                        any(
                            fAttr_existing.get(key) == fAttr_created.get(key) for fAttr_existing in dtng_metadata_fixture_existing_attributes
                        )
                    )
                else:
                    pass

    def test_featureAttributes_import_create_using_source_featureAttributes(self):
        """Import feature-attributes from a metadata to another one.
        """
        # basic usage - FROM a metadata with feature-attributes TO one without
        vector_metadata_fixture_existing_attributes = self.isogeo.metadata.attributes.listing(
            self.vector_metadata_fixture_existing
        )
        self.vector_metadata_fixture_existing.featureAttributes = vector_metadata_fixture_existing_attributes
        self.isogeo.metadata.attributes.import_from_dataset(
            metadata_source=self.vector_metadata_fixture_existing,
            metadata_dest=self.vector_metadata_fixture_created,
            mode="add",
        )
        vector_metadata_fixture_created_attributes = self.isogeo.metadata.attributes.listing(
            self.vector_metadata_fixture_created
        )
        for fAttr_created in vector_metadata_fixture_created_attributes:
            for key in fAttr_created:
                if key != "_id":
                    self.assertTrue(
                        any(
                            fAttr_existing.get(key) == fAttr_created.get(key) for fAttr_existing in vector_metadata_fixture_existing_attributes
                        )
                    )
                else:
                    pass
        dtng_metadata_fixture_existing_attributes = self.isogeo.metadata.attributes.listing(
            self.dtng_metadata_fixture_existing
        )
        self.dtng_metadata_fixture_existing.featureAttributes = dtng_metadata_fixture_existing_attributes
        self.isogeo.metadata.attributes.import_from_dataset(
            metadata_source=self.dtng_metadata_fixture_existing,
            metadata_dest=self.dtng_metadata_fixture_created,
            mode="add",
        )
        dtng_metadata_fixture_created_attributes = self.isogeo.metadata.attributes.listing(
            self.dtng_metadata_fixture_created
        )
        for fAttr_created in dtng_metadata_fixture_created_attributes:
            for key in fAttr_created:
                if key != "_id":
                    self.assertTrue(
                        any(
                            fAttr_existing.get(key) == fAttr_created.get(key) for fAttr_existing in dtng_metadata_fixture_existing_attributes
                        )
                    )
                else:
                    pass

    def _create_metadata_with_attributes(self, attributes: list) -> Metadata:
        """Create a vector metadata holding the given feature attributes, deleted after the test."""
        md = self.isogeo.metadata.create(
            WORKGROUP_TEST_FIXTURE_UUID, metadata=Metadata(title="{} - {}".format(get_test_marker(), self.discriminator), type="vectorDataset")
        )
        self.addCleanup(self.isogeo.metadata.delete, md._id)
        for attribute in attributes:
            self.isogeo.metadata.attributes.create(md, attribute)
        return md

    def test_featureAttributes_import_update_or_add(self):
        """Import feature-attributes updating the existing ones and creating the missing ones."""
        md_source = self._create_metadata_with_attributes(
            [
                FeatureAttribute(name="ATTR_A", dataType="varchar", alias="source alias A"),
                FeatureAttribute(name="ATTR_B", dataType="integer", alias="source alias B"),
            ]
        )
        md_dest = self._create_metadata_with_attributes([FeatureAttribute(name="ATTR_A", dataType="text", alias="dest alias A")])

        self.isogeo.metadata.attributes.import_from_dataset(md_source, md_dest, mode="update_or_add")

        dest_attributes = {attr.get("name"): attr for attr in self.isogeo.metadata.attributes.listing(md_dest)}
        self.assertEqual(sorted(dest_attributes), ["ATTR_A", "ATTR_B"])
        self.assertEqual(dest_attributes.get("ATTR_A").get("alias"), "source alias A")
        self.assertEqual(dest_attributes.get("ATTR_A").get("dataType"), "varchar")
        self.assertEqual(dest_attributes.get("ATTR_B").get("alias"), "source alias B")

    def test_featureAttributes_import_update_fields_to_update(self):
        """Import feature-attributes updating only some fields of the existing ones."""
        md_source = self._create_metadata_with_attributes(
            [FeatureAttribute(name="ATTR_A", dataType="varchar", alias="source alias", description="source description", language="en")]
        )
        md_dest = self._create_metadata_with_attributes(
            [FeatureAttribute(name="ATTR_A", dataType="integer", alias="dest alias", description="dest description", language="fr")]
        )

        # unknown or matching fields are rejected
        for fields_to_update in (("alias", "unknown"), ("name",)):
            with self.assertRaises(ValueError):
                self.isogeo.metadata.attributes.import_from_dataset(md_source, md_dest, mode="update", fields_to_update=fields_to_update)

        # the data type and the language of the destination are kept
        self.isogeo.metadata.attributes.import_from_dataset(md_source, md_dest, mode="update", fields_to_update=("alias", "description"))

        dest_attribute = self.isogeo.metadata.attributes.listing(md_dest)[0]
        self.assertEqual(dest_attribute.get("alias"), "source alias")
        self.assertEqual(dest_attribute.get("description"), "source description")
        self.assertEqual(dest_attribute.get("dataType"), "integer")
        self.assertEqual(dest_attribute.get("language"), "fr")


# ##############################################################################
# ##### Stand alone program ########
# ##################################
if __name__ == "__main__":
    unittest.main()
