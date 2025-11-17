# import asyncio
# from typing import Optional, Dict, Any
# from livekit import rtc
# from livekit.rtc import Room, RoomOptions
# from livekit.api import AccessToken, VideoGrants
# from app.config import settings

# class LiveKitService:
#     def __init__(self):
#         self.room = Room()
#         self.audio_queue = asyncio.Queue()
#         self.is_connected = False
#         self.audio_source = None
#         self.audio_track = None

#     async def connect(self, room_name: str, participant_name: str) -> bool:
#         try:
#             # Create access token
#             token = AccessToken(
#                 api_key=settings.LIVEKIT_API_KEY,
#                 api_secret=settings.LIVEKIT_API_SECRET
#             )
#             token.with_identity(participant_name).with_grants(
#                 VideoGrants(
#                     room_join=True,
#                     room=room_name,
#                     can_publish=True,
#                     can_subscribe=True,
#                     can_publish_data=True
#                 )
#             )
#             jwt = token.to_jwt()

#             # Connect to room
#             await self.room.connect(
#                 settings.LIVEKIT_WS_URL,
#                 jwt,
#                 options=RoomOptions(
#                     auto_subscribe=rtc.TrackSubscriptionKind.AUDIO_ONLY
#                 )
#             )

#             # Set up event handlers
#             self.room.on("track_subscribed", self._on_track_subscribed)
#             self.room.on("track_unsubscribed", self._on_track_unsubscribed)
#             self.room.on("disconnected", self._on_disconnected)

#             self.is_connected = True
#             return True

#         except Exception as e:
#             print(f"Failed to connect to LiveKit: {str(e)}")
#             return False

#     def _on_track_subscribed(
#         self,
#         track: rtc.Track,
#         publication: rtc.TrackPublication,
#         participant: rtc.RemoteParticipant,
#     ):
#         if track.kind == rtc.TrackKind.KIND_AUDIO:
#             audio_stream = rtc.AudioStream(track)
#             asyncio.create_task(self._process_audio_stream(audio_stream))

#     async def _process_audio_stream(self, audio_stream: rtc.AudioStream):
#         async for frame in audio_stream:
#             await self.audio_queue.put(frame)

#     def _on_track_unsubscribed(
#         self,
#         track: rtc.Track,
#         publication: rtc.TrackPublication,
#         participant: rtc.RemoteParticipant,
#     ):
#         print(f"Track unsubscribed: {track.sid}")

#     def _on_disconnected(self):
#         print("Disconnected from room")
#         self.is_connected = False

#     async def send_audio(self, audio_data: bytes) -> None:
#         if not self.is_connected:
#             raise Exception("Not connected to LiveKit room")

#         # Create audio source and track on first call
#         if self.audio_source is None:
#             self.audio_source = rtc.AudioSource(sample_rate=16000, num_channels=1)
#             self.audio_track = rtc.LocalAudioTrack.create_audio_track("mic", self.audio_source)
            
#             # Publish track
#             options = rtc.TrackPublishOptions()
#             await self.room.local_participant.publish_track(self.audio_track, options)

#         # Send audio frame
#         audio_frame = rtc.AudioFrame(
#             data=audio_data,
#             sample_rate=16000,
#             num_channels=1,
#             samples_per_channel=len(audio_data) // 2
#         )
#         await self.audio_source.capture_frame(audio_frame)

#     async def disconnect(self) -> None:
#         if self.is_connected:
#             await self.room.disconnect()
#             self.is_connected = False
#             self.audio_source = None
#             self.audio_track = None


import asyncio
import logging
from typing import Optional, Dict, Any, Callable, Awaitable
from livekit import rtc
from livekit.rtc import Room, RoomOptions, TrackPublishOptions
from livekit.api import AccessToken, VideoGrants
from app.config import settings

logger = logging.getLogger(__name__)

class LiveKitService:
    def __init__(self):
        self.room = Room()
        self.audio_queue = asyncio.Queue()
        self.is_connected = False
        self.audio_source = None
        self.audio_track = None
        self.on_audio_received: Optional[Callable[[bytes], Awaitable[None]]] = None

    async def connect(self, room_name: str, participant_name: str) -> bool:
        try:
            # Create access token
            token = AccessToken(
                api_key=settings.LIVEKIT_API_KEY,
                api_secret=settings.LIVEKIT_API_SECRET
            )
            token.with_identity(participant_name).with_grants(
                VideoGrants(
                    room_join=True,
                    room=room_name,
                    can_publish=True,
                    can_subscribe=True,
                    can_publish_data=True
                )
            )
            jwt = token.to_jwt()

            # Connect to room with auto-subscribe enabled
            await self.room.connect(
                settings.LIVEKIT_WS_URL,
                jwt,
                options=RoomOptions(auto_subscribe=True)  # Changed from TrackSubscriptionKind
            )

            # Set up event handlers
            self.room.on("track_subscribed", self._on_track_subscribed)
            self.room.on("track_unsubscribed", self._on_track_unsubscribed)
            self.room.on("disconnected", self._on_disconnected)

            self.is_connected = True
            return True

        except Exception as e:
            print(f"Failed to connect to LiveKit: {str(e)}")
            return False

    def _on_track_subscribed(
        self,
        track: rtc.Track,
        publication: rtc.TrackPublication,
        participant: rtc.RemoteParticipant,
    ):
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            audio_stream = rtc.AudioStream(track)
            asyncio.create_task(self._process_audio_stream(audio_stream))

    async def _process_audio_stream(self, audio_stream: rtc.AudioStream):
        try:
            async for frame in audio_stream:
                if self.on_audio_received:
                    await self.on_audio_received(frame.data.tobytes())
                await self.audio_queue.put(frame)
        except Exception as e:
            logger.error(f"Error processing audio stream: {str(e)}")
            raise

    def _on_track_unsubscribed(
        self,
        track: rtc.Track,
        publication: rtc.TrackPublication,
        participant: rtc.RemoteParticipant,
    ):
        print(f"Track unsubscribed: {track.sid}")

    def _on_disconnected(self):
        print("Disconnected from room")
        self.is_connected = False

    async def send_audio(self, audio_data: bytes) -> None:
        if not self.is_connected:
            logger.warning("Not connected to LiveKit room, cannot send audio")
            return

        try:
            # Create audio source and track on first call
            if self.audio_source is None:
                self.audio_source = rtc.AudioSource(sample_rate=16000, num_channels=1)
                self.audio_track = rtc.LocalAudioTrack.create_audio_track("mic", self.audio_source)
                
                # Publish track
                options = TrackPublishOptions(
                    source=rtc.TrackSource.SOURCE_MICROPHONE,
                    adaptive_stream=True
                )
                await self.room.local_participant.publish_track(self.audio_track, options)
                logger.info("Published audio track to LiveKit room")

            # Send audio frame
            audio_frame = rtc.AudioFrame(
                data=audio_data,
                sample_rate=16000,
                num_channels=1,
                samples_per_channel=len(audio_data) // 2
            )
            await self.audio_source.capture_frame(audio_frame)
            
        except Exception as e:
            logger.error(f"Error sending audio to LiveKit: {str(e)}")
            raise

    async def disconnect(self) -> None:
        if self.is_connected:
            try:
                await self.room.disconnect()
                logger.info("Disconnected from LiveKit room")
            except Exception as e:
                logger.error(f"Error disconnecting from LiveKit: {str(e)}")
            finally:
                self.is_connected = False
                self.audio_source = None
                self.audio_track = None
                self.on_audio_received = None