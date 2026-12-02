# -*- coding: UTF-8 -*-
#! python3  # noqa E265

"""
    Isogeo Python SDK - Caches of workgroup objects (name, email or URL -> UUID).

    Indexed by workgroup UUID: {workgroup_id: {key: object_id}}. Each entry holds the objects listed by a workgroup, which are not
    only those it owns: licenses and specifications of Isogeo or public contacts appear in the entry of every workgroup listed.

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
    _set_key(wg_cache, key, object_id)


def wg_cache_rename(cache: dict, key: str, object_id: str):
    """Update the key of an updated object in every workgroup cache holding it.

    The owner workgroup is not needed: shared objects (Isogeo licenses, public contacts...) have none and appear in several caches.

    :param dict cache: client cache to update (ex: `isogeo._wg_licenses_names`)
    :param str key: new value of the indexed attribute (ex: the object name)
    :param str object_id: UUID of the object
    """
    for wg_cache in cache.values():
        if object_id in wg_cache.values():
            _set_key(wg_cache, key, object_id)


def _set_key(wg_cache: dict, key: str, object_id: str):
    """Register an object under a key in a workgroup cache, removing its previous keys (renamed object)."""
    for previous_key in [k for k, v in wg_cache.items() if v == object_id]:
        del wg_cache[previous_key]
    wg_cache[key] = object_id
