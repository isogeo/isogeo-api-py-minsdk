# -*- coding: UTF-8 -*-
#! python3  # noqa E265

"""Offline tests of the models (no API call).

    :Example:

    .. code-block:: python

        # for whole test
        python -m unittest tests.test_models
        # for specific test
        python -m unittest tests.test_models.TestModels.test_unexpected_fields_are_ignored
"""

# #############################################################################
# ########## Libraries #############
# ##################################

# standard library
import inspect
import unittest

# module target
import isogeo_pysdk.models as models


# #############################################################################
# ########## Classes ###############
# ##################################


class TestModels(unittest.TestCase):
    """Offline tests of the models."""

    def test_unexpected_fields_are_ignored(self):
        """Fields returned by the API but not declared in a model must not raise a TypeError
        (#355)."""
        model_classes = [
            cls
            for _, cls in inspect.getmembers(models, inspect.isclass)
            if cls.__module__.startswith("isogeo_pysdk.models")
        ]
        self.assertTrue(model_classes)
        for cls in model_classes:
            with self.subTest(model=cls.__name__):
                with self.assertLogs(cls.__module__, level="DEBUG") as logs:
                    cls(someNewApiField=1)
                self.assertIn("someNewApiField", logs.output[0])

    def test_application_creation_dict(self):
        """Application creation must send the kind and no unset attribute (#356)."""
        app = models.Application(name="x", type="group", kind="confidential")
        self.assertEqual(app.to_dict_creation(), {"kind": "confidential", "name": "x", "type": "group"})


# ##############################################################################
# ##### Stand alone program ########
# ##################################
if __name__ == "__main__":
    unittest.main()
