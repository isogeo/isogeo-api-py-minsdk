# -*- coding: UTF-8 -*-
#! python3  # noqa E265

"""Usage from the repo root folder:

    .. code-block:: python

        # for whole test
        python -m unittest tests.test_workgroups
        # for specific
        python -m unittest tests.test_workgroups.TestWorkgroups.test_workgroups_create_basic

"""

# #############################################################################
# ########## Libraries #############
# ##################################

# Standard library
import logging
import unittest
import urllib3
from os import environ
from pathlib import Path
from random import sample
from socket import gethostname
from sys import _getframe, exit
from time import gmtime, sleep, strftime

# 3rd party
from dotenv import load_dotenv

# module target
from isogeo_pysdk import Contact, Isogeo, Workgroup

from isogeo_pysdk.enums import WorkgroupStatisticsTags

# #############################################################################
# ######## Globals #################
# ##################################

if Path("dev.env").exists():
    load_dotenv("dev.env", override=True)

# host machine name - used as discriminator
hostname = gethostname()

# API access
METADATA_TEST_FIXTURE_UUID = environ.get("ISOGEO_FIXTURES_METADATA_COMPLETE")
WORKGROUP_TEST_FIXTURE_UUID = environ.get("ISOGEO_WORKGROUP_TEST_UUID")
WORKGROUP_TEST_FIXTURE_UUID_ML = environ.get("ISOGEO_WORKGROUP_TEST_UUID_ML")

# #############################################################################
# ########## Helpers ###############
# ##################################


def get_test_marker():
    """Returns the function name."""
    return "TEST_PySDK - {}".format(_getframe(1).f_code.co_name)


# #############################################################################
# ########## Classes ###############
# ##################################
class TestWorkgroups(unittest.TestCase):
    """Test Workgroup model of Isogeo API."""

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

        # class vars and attributes
        cls.li_fixtures_to_delete = []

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

    def setUp(self):
        """Executed before each test."""
        # tests stuff
        self.discriminator = "{}_{}".format(
            hostname, strftime("%Y-%m-%d_%H%M%S", gmtime())
        )

    def tearDown(self):
        """Executed after each test."""
        sleep(0.5)
        pass

    @classmethod
    def tearDownClass(cls):
        """Executed after the last test."""
        # clean created workgroups
        if len(cls.li_fixtures_to_delete):
            for i in cls.li_fixtures_to_delete:
                cls.isogeo.workgroup.delete(workgroup_id=i)
        # close sessions
        cls.isogeo.close()

    # -- TESTS ---------------------------------------------------------
    # -- POST --
    def test_workgroups_create_basic(self):
        """POST :groups/}"""
        # var
        workgroup_name = "{} - {}".format(get_test_marker(), self.discriminator)

        # create local object
        contact_owner = Contact(
            name=workgroup_name, email="test@isogeo.com"
        )  # to create a workgroup, a contact is required
        workgroup = Workgroup(contact=contact_owner)
        # create it online
        new_workgroup = self.isogeo.workgroup.create(workgroup=workgroup)

        # checks
        self.assertEqual(new_workgroup.contact.get("name"), workgroup_name)

        self.assertTrue(self.isogeo.workgroup.exists(new_workgroup._id))

        # add created workgroup to deletion
        self.li_fixtures_to_delete.append(new_workgroup._id)

    def test_workgroups_create_checking_multilingualism(self):
        """POST :groups/}"""
        # var
        workgroup_name = "{} - {}".format(get_test_marker(), self.discriminator)

        # create local object
        contact_owner = Contact(
            name=workgroup_name, email="test@isogeo.com"
        )  # to create a workgroup, a contact is required

        # first test, specifying no metadataLanguage and no availableLanguages
        workgroup = Workgroup(contact=contact_owner, isMultilingual=True)
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.create(workgroup=workgroup, check_multilingualism=1)
        # second test, specifying no metadataLanguage but availableLanguages
        workgroup = Workgroup(
            contact=contact_owner,
            isMultilingual=True,
            availableLanguages=[{"iid": 1, "code": "en"}]
        )
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.create(workgroup=workgroup, check_multilingualism=1)
        # third test, specifying metadataLanguage that does not belong to availableLanguages
        workgroup = Workgroup(
            contact=contact_owner,
            isMultilingual=True,
            availableLanguages=[{"iid": 1, "code": "en"}],
            metadataLanguage="fr"
        )
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.create(workgroup=workgroup, check_multilingualism=1)
        # fourth test, specifying metadataLanguage but no availableLanguages
        workgroup = Workgroup(
            contact=contact_owner,
            isMultilingual=True,
            metadataLanguage="fr"
        )
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.create(workgroup=workgroup, check_multilingualism=1)

    # def test_workgroups_create_complete(self):
    #     """POST :groups/}"""
    #     # to create a workgroup, a contact is required
    #     existing_wg = Workgroup(self.isogeo.workgroup(workgroup_id=WORKGROUP_TEST_FIXTURE_UUID))
    #     new_wg = self.isogeo.create(workgroup=existing_wg)

    #     # checks
    #     self.assertEqual(
    #         new_wg.contact.get("name"), "TEST_UNIT_AUTO {}".format(self.discriminator)
    #     )
    #     # self.assertTrue(self.isogeo.exists(new_wg.get("_id")))

    #     # add created workgroup to deletion
    #     # self.li_fixtures_to_delete.append(new_wg._id)

    def test_workgroups_create_checking_name(self):
        """POST :groups/}"""
        # vars
        name_to_be_unique = "TEST_UNIT_AUTO UNIQUE"

        # create local object
        contact_owner = Contact(
            name=name_to_be_unique
        )  # to create a workgroup, a contact is required
        workgroup_local = Workgroup(contact=contact_owner)

        # create it online
        workgroup_new_1 = self.isogeo.workgroup.create(
            workgroup=workgroup_local, check_exists=0
        )

        # try to create a workgroup with the same name
        workgroup_new_2 = self.isogeo.workgroup.create(
            workgroup=workgroup_local, check_exists=1
        )

        # check if object has not been created
        self.assertEqual(workgroup_new_2, False)

        # add created workgroup to deletion
        self.li_fixtures_to_delete.append(workgroup_new_1._id)

    # -- GET --
    def test_workgroups_listing_global(self):
        """GET :groups/"""
        # retrieve workgroup workgroups
        wg_workgroups = self.isogeo.workgroup.listing(caching=1)
        self.assertIsInstance(wg_workgroups, list)
        # parse and test object loader
        for i in wg_workgroups:
            workgroup = Workgroup(**i)
            # tests attributes structure
            self.assertTrue(hasattr(workgroup, "_abilities"))
            self.assertTrue(hasattr(workgroup, "_created"))
            self.assertTrue(hasattr(workgroup, "_id"))
            self.assertTrue(hasattr(workgroup, "_modified"))
            self.assertTrue(hasattr(workgroup, "_tag"))
            self.assertTrue(hasattr(workgroup, "areKeywordsRestricted"))
            self.assertTrue(hasattr(workgroup, "canCreateLegacyServiceLinks"))
            self.assertTrue(hasattr(workgroup, "canCreateMetadata"))
            self.assertTrue(hasattr(workgroup, "code"))
            self.assertTrue(hasattr(workgroup, "contact"))
            self.assertTrue(hasattr(workgroup, "hasCswClient"))
            self.assertTrue(hasattr(workgroup, "limits"))
            self.assertTrue(hasattr(workgroup, "keywordsCasing"))
            self.assertTrue(hasattr(workgroup, "metadataLanguage"))
            self.assertTrue(hasattr(workgroup, "themeColor"))

            # specific
            self.assertTrue(hasattr(workgroup, "name"))
            # tests attributes value

    def test_workgroup_detailed(self):
        """GET :groups/{workgroup_uuid}"""
        # retrieve workgroups
        workgroups = self.isogeo.workgroup.listing(caching=0)

        # pick one workgroup
        workgroup_id = sample(workgroups, 1)[0]

        # check both exist
        self.assertTrue(self.isogeo.workgroup.exists(workgroup_id.get("_id")))

        # get and check both
        workgroup = self.isogeo.workgroup.get(workgroup_id.get("_id"))

        self.assertIsInstance(workgroup, Workgroup)

    def test_workgroup_detailed_multilingual(self):
        """GET :groups/{workgroup_uuid}"""
        # retrieve multilingual workgroup
        multilingual_workgroup = self.isogeo.workgroup.get(WORKGROUP_TEST_FIXTURE_UUID_ML)

        self.assertIsInstance(multilingual_workgroup, Workgroup)

        self.assertTrue(hasattr(multilingual_workgroup, "metadataLanguage"))
        self.assertIsNot(multilingual_workgroup.metadataLanguage, None)
        self.assertIsInstance(multilingual_workgroup.metadataLanguage, str)
        self.assertIsNot(len(multilingual_workgroup.metadataLanguage), 0)

        self.assertTrue(hasattr(multilingual_workgroup, "isMultilingual"))
        self.assertIsNot(multilingual_workgroup.isMultilingual, None)
        self.assertIsInstance(multilingual_workgroup.isMultilingual, bool)
        self.assertTrue(multilingual_workgroup.isMultilingual)

        self.assertTrue(hasattr(multilingual_workgroup, "availableLanguages"))
        self.assertIsNot(multilingual_workgroup.availableLanguages, None)
        self.assertIsInstance(multilingual_workgroup.availableLanguages, list)
        self.assertIsNot(len(multilingual_workgroup.availableLanguages), 0)
        self.assertTrue(
            all(
                "code" in language and isinstance(language.get("code"), str)
                for language in multilingual_workgroup.availableLanguages
            )
        )

    def test_workgroup_coordinate_systems(self):
        """GET :groups/{workgroup_uuid}/coordinate-systems."""
        # get
        workgroup_coordinate_systems = self.isogeo.workgroup.coordinate_systems(
            WORKGROUP_TEST_FIXTURE_UUID
        )

        # check
        self.assertIsInstance(workgroup_coordinate_systems, list)

    def test_workgroup_invitations(self):
        """GET :groups/{workgroup_uuid}/invitations."""
        # get
        workgroup_invitations = self.isogeo.workgroup.invitations(
            WORKGROUP_TEST_FIXTURE_UUID
        )
        # check
        self.assertIsInstance(workgroup_invitations, list)

    def test_workgroup_limits(self):
        """GET :groups/{workgroup_uuid}/limits."""
        # get
        workgroup_limits = self.isogeo.workgroup.limits(WORKGROUP_TEST_FIXTURE_UUID)
        # check
        self.assertIsInstance(workgroup_limits, dict)

    def test_workgroup_memberships(self):
        """GET :groups/{workgroup_uuid}/memberships."""
        # get
        workgroup_memberships = self.isogeo.workgroup.memberships(
            WORKGROUP_TEST_FIXTURE_UUID
        )
        # check
        self.assertIsInstance(workgroup_memberships, list)

    def test_workgroup_statistics(self):
        """GET :groups/{workgroup_uuid}/statistics."""
        # get
        workgroup_statistics = self.isogeo.workgroup.statistics(
            WORKGROUP_TEST_FIXTURE_UUID
        )
        # check
        self.assertIsInstance(workgroup_statistics, dict)
        self.assertEqual(len(workgroup_statistics), 12)

    def test_workgroup_statistics_tag(self):
        """GET :groups/{workgroup_uuid}/statistics/tag/{tag_name}"""
        # get
        for i in WorkgroupStatisticsTags:
            workgroup_statistics_tag = self.isogeo.workgroup.statistics_by_tag(
                WORKGROUP_TEST_FIXTURE_UUID, i.value
            )
            # check
            self.assertIsInstance(workgroup_statistics_tag, (list, tuple))

        # test bad tag
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.statistics_by_tag(
                WORKGROUP_TEST_FIXTURE_UUID, "coordinateSystem"
            )

    # -- PUT/PATCH --
    def test_workgroups_update(self):
        """PUT :groups/{workgroup_uuid}"""
        workgroup_name = get_test_marker()
        # create local object
        contact_owner = Contact(
            name=workgroup_name, email="test@isogeo.com"
        )  # to create a workgroup, a contact is required
        workgroup_local = Workgroup(contact=contact_owner)

        workgroup_fixture = self.isogeo.workgroup.create(
            workgroup=workgroup_local,
            check_exists=0,
        )

        # modify local object
        workgroup_fixture.hasAGSScan = True
        workgroup_fixture.hasCswClient = True
        workgroup_fixture.hasNewScriptScan = True
        workgroup_fixture.hasScanFme = True
        workgroup_fixture.areKeywordsRestricted = False
        workgroup_fixture.metadataLanguage = "fr"

        # update the online workgroup
        workgroup_fixture = self.isogeo.workgroup.update(workgroup_fixture)
        # check if the change is effective
        workgroup_fixture_updated = self.isogeo.workgroup.get(workgroup_fixture._id)

        self.assertTrue(workgroup_fixture_updated.hasAGSScan)
        self.assertTrue(workgroup_fixture.hasCswClient)
        self.assertTrue(workgroup_fixture.hasNewScriptScan)
        self.assertTrue(workgroup_fixture.hasScanFme)
        self.assertFalse(workgroup_fixture.areKeywordsRestricted)
        self.assertEqual(workgroup_fixture.metadataLanguage, "fr")

        # add created workgroup to deletion
        self.li_fixtures_to_delete.append(workgroup_fixture_updated._id)

    def test_workgroups_update_keeps_api_fields(self):
        """PUT :groups/{workgroup_uuid} - fields added to the API are sent back on update (#355)"""
        workgroup_fixture = self.isogeo.workgroup.create(
            workgroup=Workgroup(contact=Contact(name=get_test_marker(), email="test@isogeo.com")), check_exists=0
        )
        self.li_fixtures_to_delete.append(workgroup_fixture._id)

        # set the fields added to the API (2.30 and 2.31)
        workgroup_fixture = self.isogeo.workgroup.get(workgroup_fixture._id)
        sort_supported = workgroup_fixture.defaultSort is not None  # API >= 2.31
        workgroup_fixture.hasAIFunctionalities = True
        workgroup_fixture.context = "Workgroup context"
        if sort_supported:
            workgroup_fixture.defaultSort = "-_modified"
        self.isogeo.workgroup.update(workgroup_fixture)

        # update another field from the retrieved workgroup: the API fields must be kept
        workgroup_fixture = self.isogeo.workgroup.get(workgroup_fixture._id)
        workgroup_fixture.metadataLanguage = "en"
        self.isogeo.workgroup.update(workgroup_fixture)

        workgroup_updated = self.isogeo.workgroup.get(workgroup_fixture._id)
        self.assertEqual(workgroup_updated.metadataLanguage, "en")
        self.assertTrue(workgroup_updated.hasAIFunctionalities)
        self.assertEqual(workgroup_updated.context, "Workgroup context")
        if sort_supported:
            self.assertEqual(workgroup_updated.defaultSort, "-_modified")

    def test_workgroups_update_multilingual(self):

        # retrieve multilingual workgroup
        multilingual_workgroup = self.isogeo.workgroup.get(WORKGROUP_TEST_FIXTURE_UUID_ML)
        initial_metadataLanguage = multilingual_workgroup.metadataLanguage

        self.assertIsInstance(multilingual_workgroup, Workgroup)

        self.assertTrue(hasattr(multilingual_workgroup, "metadataLanguage"))
        self.assertIsNot(multilingual_workgroup.metadataLanguage, None)
        self.assertIsInstance(multilingual_workgroup.metadataLanguage, str)
        self.assertIsNot(len(multilingual_workgroup.metadataLanguage), 0)

        multilingual_workgroup.metadataLanguage = "pt"
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.update(workgroup=multilingual_workgroup, check_multilingualism=1)
        multilingual_workgroup.metadataLanguage = None
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.update(workgroup=multilingual_workgroup, check_multilingualism=1)

        new_metadataLanguage = "fr" if initial_metadataLanguage != "fr" else "en"
        multilingual_workgroup.metadataLanguage = new_metadataLanguage
        self.isogeo.workgroup.update(workgroup=multilingual_workgroup, check_multilingualism=1)
        multilingual_workgroup_updated = self.isogeo.workgroup.get(multilingual_workgroup._id)

        self.assertEqual(multilingual_workgroup_updated.metadataLanguage, new_metadataLanguage)

        multilingual_workgroup.metadataLanguage = initial_metadataLanguage
        self.isogeo.workgroup.update(workgroup=multilingual_workgroup, check_multilingualism=1)
        multilingual_workgroup_reset = self.isogeo.workgroup.get(multilingual_workgroup._id)

        self.assertEqual(multilingual_workgroup_reset.metadataLanguage, initial_metadataLanguage)

    def test_workgroups_update_checking_multilingualism(self):
        """PUT :groups/{workgroup_uuid}"""
        workgroup_name = get_test_marker()
        # create local object
        contact_owner = Contact(
            name=workgroup_name, email="test@isogeo.com"
        )  # to create a workgroup, a contact is required
        workgroup_local = Workgroup(contact=contact_owner)

        workgroup_fixture = self.isogeo.workgroup.create(
            workgroup=workgroup_local,
            check_exists=0,
        )
        # add created workgroup to deletion
        self.li_fixtures_to_delete.append(workgroup_fixture._id)

        self.assertTrue(hasattr(workgroup_fixture, "metadataLanguage"))
        self.assertIsNone(workgroup_fixture.metadataLanguage)

        # modify local object
        workgroup_fixture.isMultilingual = True
        # first test, specifying no metadataLanguage and no availableLanguages
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.update(workgroup=workgroup_fixture, check_multilingualism=1)
        # second test, specifying no metadataLanguage but availableLanguages
        workgroup_fixture.availableLanguages = [{"iid": 1, "code": "en"}]
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.update(workgroup=workgroup_fixture, check_multilingualism=1)
        # third test, specifying metadataLanguage that does not belong to availableLanguages
        workgroup_fixture.metadataLanguage = "fr"
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.update(workgroup=workgroup_fixture, check_multilingualism=1)
        # fourth test, specifying metadataLanguage but no availableLanguages
        workgroup_fixture.availableLanguages = []
        with self.assertRaises(ValueError):
            self.isogeo.workgroup.update(workgroup=workgroup_fixture, check_multilingualism=1)


# ##############################################################################
# ##### Stand alone program ########
# ##################################
if __name__ == "__main__":
    unittest.main()
