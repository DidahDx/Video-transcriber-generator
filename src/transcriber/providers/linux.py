"""Use an existing unlocked Secret Service default collection only."""

from contextlib import closing, contextmanager

import secretstorage


@contextmanager
def _lookup(service):
    with closing(secretstorage.dbus_init()) as bus:
        collection = secretstorage.Collection(bus)
        if collection.is_locked():
            raise RuntimeError("Locked collection")
        attributes = {"application": "video-transcriber", "service": service}
        items = list(collection.search_items(attributes))
        if len(items) > 1 or (items and items[0].is_locked()):
            raise RuntimeError("Ambiguous or locked credential")
        yield collection, attributes, items[0] if items else None


def exists(service):
    with _lookup(service) as (_, _, item):
        return item is not None


def read(service):
    with _lookup(service) as (_, _, item):
        return item.get_secret() if item else None


def write(service, value, replace):
    with _lookup(service) as (collection, attributes, item):
        if (item is not None) != replace:
            raise RuntimeError("Credential state changed")
        if replace:
            item.set_secret(value)
        else:
            collection.create_item(service, attributes, value, replace=False)


def remove(service):
    with _lookup(service) as (_, _, item):
        item.delete()
