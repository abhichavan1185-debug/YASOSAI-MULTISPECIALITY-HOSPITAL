class ResourceRegistry:
    """Records every CRUD resource exposed by the API so the UI can build forms/tables from real metadata."""

    _items = {}

    @classmethod
    def register(cls, app, route, view_class):
        cls._items[f"{app}/{route}"] = {"app": app, "route": route, "view": view_class}

    @classmethod
    def items(cls):
        return cls._items

    @classmethod
    def endpoint_for_model(cls, model):
        for key, item in cls._items.items():
            if item["view"].model is model:
                return key
        return None
