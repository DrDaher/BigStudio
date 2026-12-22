from PySide6.QtCore import QObject, QTimer, Qt, Signal

from core.w3d_animation import (
    apply_animation_frame,
    restore_bind_pose
)


class W3DAnimationController(QObject):
    errorOccurred = Signal(str)

    def __init__(self, viewer, panel, parent=None):
        super().__init__(parent)

        self.viewer = viewer
        self.panel = panel

        self.animations = []
        self.active_index = -1
        self.current_frame = -1
        self.finished = False

        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.advance)

        panel.animationActivated.connect(self.activate)
        panel.previousFrameRequested.connect(self.previous_frame)
        panel.playRequested.connect(self.play)
        panel.pauseRequested.connect(self.pause)
        panel.stopRequested.connect(self.stop)
        panel.nextFrameRequested.connect(self.next_frame)

    def append_animation(self, animation):
        model = self.viewer.model

        if model is None:
            raise ValueError("No W3D model loaded")

        if not model.skeleton:
            raise ValueError("Model has no loaded skeleton")

        if (
            model.skeleton_name.casefold()
            != animation.hierarchy_name.casefold()
        ):
            raise ValueError(
                "Animation hierarchy does not match model skeleton"
            )

        for channel in animation.channels:
            if not 0 <= channel.pivot_index < len(model.skeleton):
                raise ValueError("Invalid animation pivot index")

            expected_length = {
                0: 1,
                1: 1,
                2: 1,
                6: 4
            }.get(channel.channel_type)

            if expected_length is None:
                raise ValueError(
                    f"Unsupported animation channel: "
                    f"{channel.channel_type}"
                )

            if channel.vector_length != expected_length:
                raise ValueError("Invalid animation channel length")

        self.animations.append(animation)
        self.panel.append_animation(animation.name)

    def clear(self):
        self.timer.stop()
        self.animations.clear()
        self.active_index = -1
        self.current_frame = -1
        self.finished = False
        self.panel.clear()

    def active_animation(self):
        if 0 <= self.active_index < len(self.animations):
            return self.animations[self.active_index]

        return None

    def show_frame(self, frame):
        animation = self.active_animation()
        model = self.viewer.model

        if animation is None or model is None:
            self.timer.stop()
            return False

        try:
            apply_animation_frame(model, animation, frame)

            self.current_frame = frame
            self.viewer.update()

            return True

        except Exception as error:
            self.timer.stop()
            self.errorOccurred.emit(str(error))
            return False

    def activate(self, index):
        if not 0 <= index < len(self.animations):
            return

        self.timer.stop()
        self.active_index = index
        self.current_frame = -1
        self.finished = False

        if not self.show_frame(0):
            return

        animation = self.active_animation()

        if animation.frame_count <= 1:
            self.finished = True
            return

        interval = max(
            1,
            round(1000 / animation.frame_rate)
        )

        self.timer.start(interval)

    def play(self):
        index = self.panel.current_index()

        if not 0 <= index < len(self.animations):
            return

        if (
            index != self.active_index
            or self.current_frame < 0
            or self.finished
        ):
            self.activate(index)
            return

        if self.timer.isActive():
            return

        animation = self.active_animation()

        if self.current_frame >= animation.frame_count - 1:
            self.activate(index)
            return

        interval = max(
            1,
            round(1000 / animation.frame_rate)
        )

        self.timer.start(interval)

    def pause(self):
        self.timer.stop()

    def stop(self):
        self.timer.stop()
        self.current_frame = -1
        self.finished = False

        if self.viewer.model is not None:
            try:
                restore_bind_pose(self.viewer.model)
                self.viewer.update()

            except Exception as error:
                self.errorOccurred.emit(str(error))

    def advance(self):
        animation = self.active_animation()

        if animation is None:
            self.timer.stop()
            return

        frame = self.current_frame + 1

        if frame >= animation.frame_count:
            self.timer.stop()
            self.finished = True
            return

        if self.show_frame(frame):
            if frame == animation.frame_count - 1:
                self.timer.stop()
                self.finished = True

    def step_frame(self, direction):
        self.timer.stop()

        index = self.panel.current_index()

        if not 0 <= index < len(self.animations):
            return

        if index != self.active_index:
            self.active_index = index
            self.current_frame = -1

        animation = self.active_animation()

        if self.current_frame < 0:
            frame = 0
        else:
            frame = max(
                0,
                min(
                    animation.frame_count - 1,
                    self.current_frame + direction
                )
            )

        if self.show_frame(frame):
            self.finished = (
                frame == animation.frame_count - 1
            )

    def previous_frame(self):
        self.step_frame(-1)

    def next_frame(self):
        self.step_frame(1)
