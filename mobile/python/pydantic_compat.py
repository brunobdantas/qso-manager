"""Runs the desktop backend, written for pydantic 2, on pydantic 1.

pydantic 2 needs a compiled core that is not published for Android. The backend
uses a small part of its API, and this module adds that part to pydantic 1:
``model_config``/``ConfigDict``, ``model_dump``, ``model_rebuild``, ``min_length``/``max_length``
on lists, and ``pydantic_settings``. ``install`` must run before the backend is
imported. The backend's own tests run on top of it in CI.
"""
from __future__ import annotations

import sys
import types
import typing

import pydantic
from pydantic import fields, main

_LISTS = (list, typing.List)


def _is_list(annotation) -> bool:
    """True for List[...] and Optional[List[...]], also as text."""
    if isinstance(annotation, str):
        text = annotation.replace("typing.", "").replace(" ", "")
        if text.startswith("Optional["):
            text = text[len("Optional["):]
        return text.startswith(("List[", "list["))
    origin = typing.get_origin(annotation)
    if origin is typing.Union:
        return any(_is_list(item) for item in typing.get_args(annotation))
    return annotation in _LISTS or origin is list


def _v1_config(values: dict) -> type:
    values = dict(values)
    if "from_attributes" in values:
        values["orm_mode"] = values.pop("from_attributes")
    return type("Config", (), values)


class _Meta(main.ModelMetaclass):
    def __new__(mcs, name, bases, namespace, **kwargs):
        config = namespace.pop("model_config", None)
        if config is not None:
            namespace["Config"] = _v1_config(config)
        annotations = namespace.get("__annotations__", {})
        for field, value in namespace.items():
            if isinstance(value, fields.FieldInfo) and _is_list(annotations.get(field)):
                value.min_items, value.min_length = value.min_length, None
                value.max_items, value.max_length = value.max_length, None
        return super().__new__(mcs, name, bases, namespace, **kwargs)


class BaseModel(pydantic.BaseModel, metaclass=_Meta):
    def model_dump(self, **kwargs):
        return self.dict(**kwargs)

    @classmethod
    def model_validate(cls, value):
        return cls.from_orm(value) if cls.__config__.orm_mode and not isinstance(value, dict) else cls.parse_obj(value)

    @classmethod
    def model_rebuild(cls, **_kwargs):
        cls.update_forward_refs(**vars(sys.modules[cls.__module__]))


class BaseSettings(pydantic.BaseSettings, metaclass=_Meta):
    pass


def install() -> None:
    pydantic.BaseModel = BaseModel
    pydantic.ConfigDict = dict
    settings = types.ModuleType("pydantic_settings")
    settings.BaseSettings = BaseSettings
    settings.SettingsConfigDict = dict
    sys.modules["pydantic_settings"] = settings
