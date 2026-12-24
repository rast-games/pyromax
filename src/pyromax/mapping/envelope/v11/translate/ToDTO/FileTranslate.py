from __future__ import annotations

import base64
from abc import ABC, abstractmethod
from http import HTTPStatus
from io import BytesIO
from typing import TYPE_CHECKING, Any, Generic, Self, TypeVar, cast

import aiohttp
from pydantic import BaseModel, Field

from ......exceptions import AttachmentUploadError, DownloadFileError

# from ...payloads.models import BaseFilePayloadMapping, VideoPayloadMapping, PhotoPayloadMapping, FilePayloadMapping
from ......models.Attachments import (
    BaseFileAttachment,
    FileAttachment,
    PhotoAttachment,
    VideoAttachment,
    VideoNoteAttachment,
    VoiceAttachment,
)
from .....bases import BaseMapper
from ...constants import Opcode
from ...methods.immutable import GetAudioSourcesMethod, GetFileLinkMethod
from ...payloads.models import (
    BaseFileMappingModel,
    FileMappingModel,
    PhotoMappingModel,
    VideoMappingModel,
    VideoNoteMappingModel,
    VoiceMappingModel,
)
from ...payloads.requests import (
    FileToPayloadRequest,
    PhotoToPayloadRequest,
    VideoToPayloadRequest,
)

if TYPE_CHECKING:
    from ......protocol import BaseMaxProtocol
    from ...Mapper import Mapper

try:
    import tinytag
except ImportError:
    tinytag = None  # type: ignore[assignment]

BodyType = TypeVar("BodyType")
DumpReturn_co = TypeVar("DumpReturn_co", bound=BaseFileMappingModel, covariant=True)


def _as_envelope_mapper(
    mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel],
) -> Mapper:
    return cast("Mapper", mapper)


class BaseFileMapping(
    BaseFileAttachment,
    BaseModel,
    ABC,
    Generic[BodyType, DumpReturn_co],
):
    data: bytes | None = Field(repr=False)
    url: str | None = None
    uploaded: bool = False
    file_size: int
    file_name: str | None = None

    @classmethod
    async def create_file_obj(
        cls,
        data: bytes | None,
        upload_url: str,
        uploaded: bool = False,
        file_size: int | None = None,
        **kwargs: Any,
    ) -> Self:
        """Create file obj.

        :param data: Contextual data passed through the processing pipeline.
        :type data: bytes | None
        :param upload_url: The upload url value.
        :type upload_url: str
        :param uploaded: The uploaded value.
        :type uploaded: bool
        :param file_size: The file size value.
        :type file_size: int | None
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        :returns: The current instance.
        :rtype: Self
        :raises RuntimeError: If need upload_url or uploaded.
        :raises RuntimeError: If need data or uploaded.
        """
        if not upload_url and not uploaded:
            raise AttachmentUploadError("need upload_url or uploaded")
        if not data and not uploaded:
            raise AttachmentUploadError("need data or uploaded")
        if not file_size:
            if data:
                file_size = len(data)
            else:
                file_size = 0

        self = cls(data=data, uploaded=uploaded, file_size=file_size, **kwargs)
        if uploaded:
            return self
        await self._upload_data_to_url(upload_url=upload_url)
        return self

    @abstractmethod
    def dump_it(self) -> list[DumpReturn_co]:
        """Dump it.

        :returns: The resulting collection.
        :rtype: list[DumpReturn_co]
        """

    async def _upload_data_to_url(self, upload_url: str) -> None:
        """Upload data to url.

        :param upload_url: The upload url value.
        :type upload_url: str
        """
        try:
            async with aiohttp.ClientSession() as session, session.post(
                url=upload_url,
                data=self.body,
                headers=self.headers,
            ) as response:
                if response.status != HTTPStatus.OK:
                    raise AttachmentUploadError(
                        "upload failed with status " f"{response.status}"
                    )
                await self._parse_response(response=response)
        except aiohttp.ClientError as e:
            raise AttachmentUploadError("failed to upload data to url") from e

    @property
    def headers(self) -> dict[str, str] | None:
        """Just base headers for Video/File and etc.
        In Photo class this getter need to overwrite

        :returns: The resulting dict[str, str] | None value.
        :rtype: dict[str, str] | None
        """
        return {
            "Content-Disposition": f"attachment; filename={self.file_name}",
            "Content-Range": f"0-{self.file_size - 1}/{self.file_size}",
            "Content-Length": str(self.file_size),
            "Connection": "keep-alive",
        }

    @property
    def body(self) -> BodyType:
        """Body.

        :returns: The resulting BodyType value.
        :rtype: BodyType
        """
        return cast(BodyType, self.data)

    @property
    @abstractmethod
    def to_payload(self) -> list[dict[str, Any]]:
        """To payload.

        :returns: The resulting collection.
        :rtype: list[dict[str, Any]]
        """

    async def _parse_response(self, response: aiohttp.ClientResponse) -> None:
        """Parse response.

        :param response: Protocol response to process.
        :type response: aiohttp.ClientResponse
        """
        self.uploaded = True

    @staticmethod
    @abstractmethod
    async def get_url_to_download(
        mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel],
        file: Any,
        **kwargs: Any,
    ) -> str | None:
        """Retrieve url to download.

        :param mapper: Mapper backend or mapper instance.
        :type mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel]
        :param file: File attachment to process.
        :type file: Any
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        :returns: The resulting str | None value.
        :rtype: str | None
        """


class PhotoMapping(
    BaseFileMapping[dict[str, bytes] | None, PhotoMappingModel],
    PhotoAttachment,
):
    photo_ids: list[str] = []
    photo_tokens: list[str] = []

    def dump_it(self) -> list[PhotoMappingModel]:
        """Dump it.

        :returns: The resulting collection.
        :rtype: list[PhotoMappingModel]
        """
        dumped = []
        for i, photo in enumerate(self.to_payload):
            dumped.append(
                PhotoMappingModel(
                    type="PHOTO",
                    uploaded=self.uploaded,
                    photo_id=(
                        self.photo_ids[i]
                        if photo["photoToken"] in self.photo_tokens
                        else None
                    ),
                    **photo,
                )
            )
        return dumped

    @property
    def headers(self) -> None:
        """Photo not need headers"""
        return None

    @property
    def body(self) -> dict[str, bytes]:
        """Body.

        :returns: The resulting dict[str, bytes] value.
        :rtype: dict[str, bytes]
        :raises RuntimeError: If try a upload photo with None data attr.
        """
        if self.data is None:
            raise RuntimeError("try a upload photo with None data attr")
        return {"file": self.data}

    @staticmethod
    async def get_url_to_download(
        mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel],
        file: PhotoMappingModel,
        **kwargs: Any,
    ) -> str | None:
        """Retrieve url to download.

        :param mapper: Mapper backend or mapper instance.
        :type mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel]
        :param file: File attachment to process.
        :type file: PhotoMappingModel
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        :returns: The resulting str | None value.
        :rtype: str | None
        """
        return file.base_url

    async def _parse_response(self, response: aiohttp.ClientResponse) -> None:
        """Parse response.

        :param response: Protocol response to process.
        :type response: aiohttp.ClientResponse
        """
        json: dict[str, Any] = await response.json()
        photos: dict[str, Any] = json["photos"]
        for photo_id, photo_token in photos.items():
            self.photo_ids.append(photo_id)
            self.photo_tokens.append(photo_token["token"])

    @property
    def to_payload(self) -> list[dict[str, Any]]:
        """To payload.

        :returns: The resulting collection.
        :rtype: list[dict[str, Any]]
        """
        photos = []
        for token in self.photo_tokens:
            photos.append(
                PhotoToPayloadRequest(type="PHOTO", photo_token=token).model_dump(
                    by_alias=True
                )
            )
        return photos


class VideoMapping(
    BaseFileMapping[bytes | None, VideoMappingModel],
    VideoAttachment,
):
    token: str
    video_id: int

    @staticmethod
    async def get_url_to_download(
        mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel],
        file: VideoMappingModel,
        **kwargs: Any,
    ) -> str | None:
        """Retrieve url to download.

        :param mapper: Mapper backend or mapper instance.
        :type mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel]
        :param file: File attachment to process.
        :type file: VideoMappingModel
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        :returns: The resulting str | None value.
        :rtype: str | None
        """
        quality = kwargs.get("quality", "MP4_720")
        method = GetFileLinkMethod(opcode=Opcode.GET_VIDEO, file=file)
        envelope_mapper = _as_envelope_mapper(mapper)
        method.mapper = envelope_mapper
        response_future = await envelope_mapper.send(method=method)
        response_envelope = response_future
        response = response_envelope.payload
        url = response.get(quality)
        if url is None:
            for value in response.values():
                if isinstance(value, str) and (
                    value.startswith(("https://maxvd", "https://v.oneme.ru"))
                ):
                    return value
        return cast(str, url)

    @property
    def to_payload(self) -> list[dict[str, Any]]:
        """To payload.

        :returns: The resulting collection.
        :rtype: list[dict[str, Any]]
        """
        return [
            VideoToPayloadRequest(
                type="VIDEO",
                video_id=self.video_id,
                token=self.token,
            ).model_dump(by_alias=True),
        ]

    def dump_it(self) -> list[VideoMappingModel]:
        """Dump it.

        :returns: The resulting collection.
        :rtype: list[VideoMappingModel]
        """
        return [
            VideoMappingModel(
                type="VIDEO",
                video_id=self.video_id,
                token=self.token,
                uploaded=self.uploaded,
            )
        ]


class DurationMixin:
    if TYPE_CHECKING:
        duration: int | None = None
        data: bytes | None

    def get_duration(self) -> int:
        if self.duration is not None:
            return self.duration

        if tinytag is None:
            raise RuntimeError(
                "Automatic video duration detection requires the 'video' extra. "
                "Install it with `uv add 'pyromax[video]'` "
                "or pass duration manually."
            )

        if self.data is None:
            raise ValueError("Cannot determine duration without file data")

        tag = tinytag.TinyTag.get(
            file_obj=BytesIO(self.data),
            tags=False,
            duration=True,
        )

        if tag.duration is None:
            raise ValueError("Failed to determine video duration.")

        return round(tag.duration * 1000)


class VideoNoteMapping(
    VideoMapping,
    BaseFileMapping[bytes | None, VideoNoteMappingModel],
    VideoNoteAttachment,
    DurationMixin,
):
    thumbhash: bytes | None = None
    duration: int | None = None

    def dump_it(self) -> list[VideoNoteMappingModel]:  # type: ignore[override]
        """Dump it.

        :returns: The resulting collection.
        :rtype: list[VideoNoteMappingModel]
        """
        return [
            VideoNoteMappingModel(
                type="VIDEO",
                video_id=self.video_id,
                token=self.token,
                uploaded=self.uploaded,
                video_type=1,
                thumbhash=self.thumbhash,
                duration=self.duration or self.get_duration(),
            )
        ]

    async def _parse_response(self, response: aiohttp.ClientResponse) -> None:
        response_json = await response.json(content_type=None)
        thumbhash = response_json.get("thumbhash")
        if thumbhash:
            thumbhash += "=" * (-len(thumbhash) % 4)
            thumbhash = base64.b64decode(thumbhash)
        self.thumbhash = thumbhash


class VoiceMapping(
    VideoMapping,
    BaseFileMapping[bytes | None, VideoMappingModel],
    VoiceAttachment,
    DurationMixin,
):
    duration: int | None = None
    wave: bytes | None = None

    @property
    def headers(self) -> dict[str, str] | None:
        """Headers.

        :returns: The resulting dict[str, str] | None value.
        :rtype: dict[str, str] | None
        """
        return {
            "Content-Disposition": f"attachment; filename={self.file_name}",
            "Content-Range": f"0-{self.file_size - 1}/{self.file_size}",
            "Content-Length": str(self.file_size),
            "Connection": "keep-alive",
            # "Content-Type": "application/octet-stream",
        }

    def dump_it(self) -> list[VoiceMappingModel]:  # type: ignore[override]
        """Dump it.

        :returns: The resulting collection.
        :rtype: list[VoiceMappingModel]
        """
        return [
            VoiceMappingModel(
                type="AUDIO",
                audio_id=self.video_id,
                token=self.token,
                uploaded=self.uploaded,
                duration=self.duration or self.get_duration(),
                wave=self.wave,
            )
        ]

    @classmethod
    async def get_url_to_download(
        cls,
        mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel],
        file: Any,
        **kwargs: Any,
    ) -> str | None:
        method = GetAudioSourcesMethod(
            token=file.token,
            audio_id=file.audio_id,
            message_id=file.message_id,
            chat_id=file.chat_id,
        )
        envelope_mapper = _as_envelope_mapper(mapper)
        method.mapper = envelope_mapper
        response_future = await envelope_mapper.send(method=method)

        response = response_future

        url = cls._extract_audio_url(response.payload)
        if url is not None:
            return url
        return None

    @staticmethod
    def _extract_audio_url(value: Any, key_hint: str | None = None) -> str | None:
        candidates: list[tuple[int, str]] = []

        def walk(node: Any, key: str | None = None) -> None:
            if isinstance(node, str):
                if not node.startswith(("https://", "http://")):
                    return
                normalized_key = (key or "").lower()
                normalized_url = node.lower()
                score = 0
                if normalized_key in {"opus", "ogg"}:
                    score += 10
                if normalized_key in {"url", "src", "source", "download"}:
                    score += 4
                if any(part in normalized_key for part in ("audio", "voice", "opus")):
                    score += 5
                if any(
                    ext in normalized_url for ext in (".ogg", ".opus", ".m4a", ".mp3")
                ):
                    score += 3
                candidates.append((score, node))
                return
            if isinstance(node, dict):
                for nested_key, nested_value in node.items():
                    walk(nested_value, str(nested_key))
                return
            if isinstance(node, (list, tuple)):
                for nested_value in node:
                    walk(nested_value, key)

        walk(value, key_hint)
        if not candidates:
            return None
        candidates.sort(key=lambda item: item[0], reverse=True)
        return candidates[0][1]


class FileMapping(
    BaseFileMapping[bytes | None, FileMappingModel],
    FileAttachment,
):
    token: str
    file_id: int

    @staticmethod
    async def get_url_to_download(
        mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel],
        file: VideoMappingModel,
        **kwargs: Any,
    ) -> str | None:
        """Retrieve url to download.

        :param mapper: Mapper backend or mapper instance.
        :type mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel]
        :param file: File attachment to process.
        :type file: VideoMappingModel
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        :returns: The resulting str | None value.
        :rtype: str | None
        """
        response_future = await _as_envelope_mapper(mapper).send(
            method=GetFileLinkMethod(opcode=Opcode.GET_FILE, file=file)
        )

        response_envelope = response_future

        response = response_envelope.payload
        url = response.get("url")

        return cast(str, url)

    @property
    def to_payload(self) -> list[dict[str, Any]]:
        """To payload.

        :returns: The resulting collection.
        :rtype: list[dict[str, Any]]
        """
        return [
            FileToPayloadRequest(
                type="FILE",
                file_id=self.file_id,
            ).model_dump(by_alias=True),
        ]

    def dump_it(self) -> list[FileMappingModel]:
        """Dump it.

        :returns: The resulting collection.
        :rtype: list[FileMappingModel]
        """
        return [
            FileMappingModel(
                type="FILE",
                token=self.token,
                uploaded=self.uploaded,
                **self.to_payload[0],
            )
        ]


FILE_TYPES: dict[
    type[BaseFileAttachment], type[BaseFileMapping[Any, BaseFileMappingModel]]
] = {
    VideoAttachment: VideoMapping,
    VoiceAttachment: VoiceMapping,
    VideoNoteAttachment: VideoNoteMapping,
    PhotoAttachment: PhotoMapping,
    FileAttachment: FileMapping,
}


FALLBACK_MODEL: type[BaseFileMapping[Any, BaseFileMappingModel]] = FileMapping


FILE_OPCODES: dict[type[BaseFileAttachment], int] = {
    VideoAttachment: Opcode.CREATE_VIDEO,
    VideoNoteAttachment: Opcode.CREATE_VIDEO,
    VoiceAttachment: Opcode.CREATE_VIDEO,
    PhotoAttachment: Opcode.CREATE_PHOTO,
    FileAttachment: Opcode.CREATE_FILE,
}

UPLOAD_TYPES: dict[type[BaseFileAttachment], int] = {
    VideoNoteAttachment: 1,
    VoiceAttachment: 2,
}
UPLOADER_TYPES: dict[type[BaseFileAttachment], int] = {
    VideoNoteAttachment: 1,
    VoiceAttachment: 1,
}

FALLBACK_FILE_OPCODE = Opcode.CREATE_FILE


async def upload_file(
    data: bytes | None,
    typeof: type[BaseFileAttachment],
    upload_url: str | None = None,
    uploaded: bool = False,
    **kwargs: Any,
) -> list[BaseFileMappingModel]:
    """Upload file.

    :param data: Contextual data passed through the processing pipeline.
    :type data: bytes | None
    :param typeof: Attachment class that determines the upload type.
    :type typeof: type[BaseFileAttachment]
    :param upload_url: The upload url value.
    :type upload_url: str | None
    :param uploaded: The uploaded value.
    :type uploaded: bool
    :param kwargs: Keyword arguments forwarded to the wrapped callable.
    :type kwargs: Any
    :returns: The resulting collection.
    :rtype: list[BaseFileMappingModel]
    """
    translate_model = FILE_TYPES.get(typeof, FALLBACK_MODEL)
    loaded_attachment = await translate_model.create_file_obj(
        data=data, upload_url=cast(str, upload_url), uploaded=uploaded, **kwargs
    )

    return loaded_attachment.dump_it()


MAPPING_MODEL_TO_FILE_MAPPING: dict[
    type[BaseFileMappingModel], type[BaseFileMapping[Any, BaseFileMappingModel]]
] = {
    PhotoMappingModel: PhotoMapping,
    VideoMappingModel: VideoMapping,
    FileMappingModel: FileMapping,
    VoiceMappingModel: VoiceMapping,
    VideoNoteMappingModel: VideoMapping,
}


async def get_file_url(
    mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel],
    file: BaseFileMappingModel,
    **kwargs: Any,
) -> str | None:
    """Retrieve file url.

    :param mapper: Mapper backend or mapper instance.
    :type mapper: BaseMapper[BaseMaxProtocol[Any, Any], BaseFileMappingModel]
    :param file: File attachment to process.
    :type file: BaseFileMappingModel
    :param kwargs: Keyword arguments forwarded to the wrapped callable.
    :type kwargs: Any
    :returns: The resulting str | None value.
    :rtype: str | None
    :raises DownloadFileError: If file has not been uploaded to chat, cannot download it(Most likely, you uploaded the attachment but did not send a message with it.).
    """

    if not file.uploaded:
        raise DownloadFileError(
            "File has not been uploaded to chat, cannot download it(Most likely, you uploaded the attachment but did not send a message with it.)"
        )
    translate_model = MAPPING_MODEL_TO_FILE_MAPPING[type(file)]

    return await translate_model.get_url_to_download(file=file, mapper=mapper, **kwargs)
# ruff: noqa: N999
