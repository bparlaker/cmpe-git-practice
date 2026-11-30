"""
A small Django file storage that keeps uploaded photos in the database.

Why: on the free Render plan the server's disk is reset after every deploy
and every time the sleeping server wakes up, so photos saved on disk were
lost. The database (PostgreSQL) is kept, so I save the photo bytes there.
For a big site a storage service like S3 would be better, but for a class
project with a few photos this is simple and costs nothing.
"""

import mimetypes

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.urls import reverse
from django.utils.deconstruct import deconstructible


@deconstructible
class DatabaseStorage(Storage):
    def _model(self):
        # I import the model here, because this file is loaded with the settings,
        # before the apps are ready.
        from .models import StoredFile

        return StoredFile

    def _open(self, name, mode="rb"):
        stored = self._model().objects.get(name=name)
        return ContentFile(bytes(stored.content), name=name)

    def _save(self, name, content):
        content.seek(0)
        data = content.read()
        self._model().objects.create(
            name=name,
            content=data,
            content_type=mimetypes.guess_type(name)[0] or "application/octet-stream",
            size=len(data),
        )
        return name

    def exists(self, name):
        # Django calls this to find a free name, for example "kilim_a1b2c3.jpg".
        return self._model().objects.filter(name=name).exists()

    def delete(self, name):
        self._model().objects.filter(name=name).delete()

    def size(self, name):
        return self._model().objects.get(name=name).size

    def url(self, name):
        return reverse("media_file", args=[name])
