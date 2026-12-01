# -*- coding: UTF-8 -*-
#! python3  # noqa E265

"""
    Isogeo Python SDK - Caches of workgroup objects (name, email or URL -> UUID).

    Indexed by workgroup UUID: {workgroup_id: {key: object_id}}.

    Used by the `check_exists` option of the `create` methods.
"""

# #############################################################################
# ########## Functions #############
# ##################################


def wg_cache_fill(cache: dict, workgroup_id: str, objects: list, key: str = "name"):
    """(Re)fill the cache of a workgroup from a listing.

    :param dict cache: client cache to fill (ex: `isogeo._wg_contacts_names`)
    :param str workgroup_id: UUID of the workgroup owning the objects
    :param list objects: objects (dicts) returned by the listing
    :param str key: object attribute to index by
    """
    cache[workgroup_id] = {obj.get(key): obj.get("_id") for obj in objects}


def wg_cache_set(cache: dict, workgroup_id: str, key: str, object_id: str):
    """Store an object in the cache of a workgroup, only if a listing has already filled this cache.

    A partial cache would make later existence checks skip the listing and miss existing objects.

    :param dict cache: client cache to update (ex: `isogeo._wg_contacts_names`)
    :param str workgroup_id: UUID of the workgroup owning the object
    :param str key: value of the indexed attribute (ex: the object name)
    :param str object_id: UUID of the object
    """
    wg_cache = cache.get(workgroup_id)
    if wg_cache is None:
        return
    # a renamed object must not stay registered under its previous key
    for previous_key in [k for k, v in wg_cache.items() if v == object_id]:
        del wg_cache[previous_key]
    wg_cache[key] = object_id
