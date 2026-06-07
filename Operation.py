import pygame
import math
import random
import Setting

VISITOR_SPRITE_PATHS = {
    "normal_walk": "assets/image/visitor/visitor_normal_walk_128_green.png",
    "angry_walk": "assets/image/visitor/visitor_angry_walk_128_green.png",
    "phone": "assets/image/visitor/visitor_phone_128_green.png",
    "touching": "assets/image/visitor/visitor_touching_128_green.png",
    "loud": "assets/image/visitor/visitor_loud_128_green.png",
    "littering": "assets/image/visitor/visitor_littering_128_green.png",
}
_VISITOR_SPRITES = None

# Setting.py의 helper 함수들을 재정의 (또는 import)
def _resolve_font(font, size=None):
    if isinstance(font, pygame.font.Font):
        return font
    if isinstance(font, str):
        if size is None:
            raise ValueError("폰트 경로가 문자열이면 size도 함께 제공해야 합니다.")
        return pygame.font.Font(font, size)
    return font


def _load_visitor_frames(path):
    frames = []
    try:
        sheet = pygame.image.load(path).convert_alpha()
        frame_width = sheet.get_width() // 4
        frame_height = sheet.get_height()
        for index in range(4):
            frame_rect = pygame.Rect(index * frame_width, 0, frame_width, frame_height)
            frame = pygame.Surface((frame_width, frame_height), pygame.SRCALPHA)
            frame.blit(sheet, (0, 0), frame_rect)
            _remove_green_background(frame)
            frame = _trim_transparent_bounds(frame)
            frames.append(frame)
    except Exception:
        frames = []
    return frames


def _remove_green_background(surface):
    width, height = surface.get_size()
    if width <= 0 or height <= 0:
        return

    # 스프라이트시트의 밝은 초록 배경을 근사치까지 투명화한다.
    surface.lock()
    try:
        for y in range(height):
            for x in range(width):
                color = surface.get_at((x, y))
                if color.g >= 120 and color.g > color.r * 1.35 and color.g > color.b * 1.35:
                    surface.set_at((x, y), (0, 0, 0, 0))
    finally:
        surface.unlock()


def _trim_transparent_bounds(surface):
    mask = pygame.mask.from_surface(surface)
    bounding_rects = mask.get_bounding_rects()
    if not bounding_rects:
        return surface

    bounds = bounding_rects[0].copy()
    for rect in bounding_rects[1:]:
        bounds.union_ip(rect)

    trimmed = pygame.Surface((max(1, bounds.width), max(1, bounds.height)), pygame.SRCALPHA)
    trimmed.blit(surface, (0, 0), bounds)
    return trimmed


def _load_visitor_sprites():
    global _VISITOR_SPRITES
    if _VISITOR_SPRITES is not None:
        return _VISITOR_SPRITES

    _VISITOR_SPRITES = {
        name: _load_visitor_frames(path)
        for name, path in VISITOR_SPRITE_PATHS.items()
    }
    return _VISITOR_SPRITES


def _draw_sky_decorations(surface, width, height, day_progress):
    # 하늘에 구름, 해/달, 새를 그려 운영 화면의 배경을 풍부하게 만든다.
    day_top = (228, 244, 255)
    day_bottom = (188, 226, 248)
    night_top = (18, 26, 52)
    night_bottom = (34, 46, 86)

    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    tick = pygame.time.get_ticks() * 0.00011

    def smoothstep(value):
        value = max(0.0, min(1.0, value))
        return value * value * (3.0 - 2.0 * value)

    blend = smoothstep(day_progress)
    for y in range(height):
        t = y / max(1, height)
        top = (
            int(day_top[0] + (night_top[0] - day_top[0]) * blend),
            int(day_top[1] + (night_top[1] - day_top[1]) * blend),
            int(day_top[2] + (night_top[2] - day_top[2]) * blend),
        )
        bottom = (
            int(day_bottom[0] + (night_bottom[0] - day_bottom[0]) * blend),
            int(day_bottom[1] + (night_bottom[1] - day_bottom[1]) * blend),
            int(day_bottom[2] + (night_bottom[2] - day_bottom[2]) * blend),
        )
        color = (
            int(top[0] + (bottom[0] - top[0]) * t),
            int(top[1] + (bottom[1] - top[1]) * t),
            int(top[2] + (bottom[2] - top[2]) * t),
        )
        pygame.draw.line(overlay, color, (0, y), (width, y))

    # 낮에는 구름과 해, 밤에는 별과 달
    if day_progress < 0.55:
        cloud_positions = [(130, 65, 0.95), (360, 52, 0.8), (640, 84, 1.05), (930, 58, 0.9), (1120, 92, 0.85)]
        for cx, cy, scale in cloud_positions:
            cloud_color = (255, 255, 255, 95)
            drift = tick * (8 + (1.0 - scale) * 3)
            cloud_x = (cx + drift) % (width + 180) - 90
            for ox, oy, r in [(-26, 4, 18), (-4, -8, 24), (18, 1, 20), (38, 6, 16)]:
                pygame.draw.circle(overlay, cloud_color, (int(cloud_x + ox * scale), int(cy + oy * scale)), int(r * scale))
            pygame.draw.ellipse(overlay, cloud_color, pygame.Rect(int(cloud_x - 40 * scale), int(cy - 10 * scale), int(84 * scale), int(32 * scale)))

        sun_x = int(1040 - day_progress * 260)
        sun_y = int(84 + day_progress * 28)
        pygame.draw.circle(overlay, (255, 215, 120, 230), (sun_x, sun_y), 28)
        pygame.draw.circle(overlay, (255, 242, 190, 80), (sun_x, sun_y), 46)
    else:
        star_color = (255, 255, 255, 180)
        star_positions = [(90, 52), (168, 96), (260, 46), (430, 78), (520, 36), (760, 48), (860, 94), (990, 40), (1140, 72)]
        for sx, sy in star_positions:
            pygame.draw.circle(overlay, star_color, (sx, sy), 2)
            pygame.draw.line(overlay, (255, 255, 255, 70), (sx - 4, sy), (sx + 4, sy), 1)
            pygame.draw.line(overlay, (255, 255, 255, 70), (sx, sy - 4), (sx, sy + 4), 1)

        moon_x = int(1010 - (day_progress - 0.55) * 170)
        moon_y = int(86 + (day_progress - 0.55) * 10)
        pygame.draw.circle(overlay, (245, 245, 255, 220), (moon_x, moon_y), 20)
        pygame.draw.circle(overlay, (210, 220, 245, 85), (moon_x, moon_y), 34)

    bird_color = (90, 110, 130, 140) if day_progress < 0.65 else (180, 190, 230, 110)
    for bx, by in [(420, 52), (455, 48), (780, 66)]:
        pygame.draw.arc(overlay, bird_color, (bx, by, 18, 10), 3.5, 5.8, 2)
        pygame.draw.arc(overlay, bird_color, (bx + 12, by, 18, 10), 3.5, 5.8, 2)

    surface.blit(overlay, (0, 0))


class Visitor:
    def __init__(self, entry_x, entry_y, museum_setup, entry_fee=100):
        # 방문객 초기화
        self.x = entry_x
        # museum_setup을 받아 바닥(y)을 계산하여 고정한다
        self.museum_setup = museum_setup
        # update()에서 참조하는 방 목록을 미리 보관
        self.museum_rooms = museum_setup.rooms if museum_setup else []
        # 기본 크기/색상
        self.size = 58
        self.color = (random.randint(150, 220), random.randint(120, 180), random.randint(100, 150))
        self.sprite_sets = _load_visitor_sprites()
        # y는 바닥 바로 위로 설정
        try:
            floor_line = self.museum_setup.base_y + self.museum_setup.room_height
            # 방문객의 바닥과 맞닿도록 세팅 (사이즈에 맞춰 정확히 올림)
            self.y = floor_line - self.size
        except Exception:
            self.y = entry_y
        
        # 방문객 상태
        self.current_room_index = -1  # -1: 입장 전, 0+: 특정 방 관찰 중, -2: 나감
        self.state = 'entering'  # entering, moving_to_room, observing, repositioning, exiting
        self.observation_time = 0  # 현재 방에서 머문 시간
        self.max_observation_time = random.randint(120, 300)  # 프레임 단위
        self.base_speed = random.uniform(1.15, 2.05)
        self.speed = self.base_speed
        self.visual_speed = self.base_speed
        self.target_x = None
        self.target_room_index = None
        self.animation_timer = random.uniform(0.0, 4.0)
        self.animation_frame = 0
        
        # 입장료에 따른 행복도 조정: 비싸면 낮음, 싸면 높음
        base_happiness = 0.5
        fee_impact = (100 - entry_fee) / 300.0  # 100원이 기준, 100원 이상이면 낮아짐
        self.happiness = max(0.0, min(1.0, base_happiness + fee_impact))
        
        self.entry_cost = entry_fee  # 입장료
        self.paid = False
        self.just_crossed_entry = False
        self.exited = False
        self.visit_value = 0  # 방문 후 받을 보상

        # 성향/행동 파라미터
        self.curiosity = random.uniform(0.75, 1.35)      # 높을수록 오래 관람
        self.patience = random.uniform(0.75, 1.35)       # 높을수록 방을 덜 건너뜀
        self.personal_space = random.randint(56, 92)     # 앞사람과의 선호 거리
        self.stop_bias = random.uniform(0.2, 0.8)        # 방 안에서 선호하는 정지 위치
        self.move_noise = random.uniform(0.05, 0.22)     # 보행 속도 변동치
        self.room_stop_bias = {}                          # room_index -> 0.0~1.0
        self.next_reposition_at = random.randint(60, 140)
        self.visited_rooms = set()
        self.popularity_recorded = set()
        self.popup_effects = []                           # 감정/반응 이펙트
        self.distress_timer = 0                           # 주변 진상으로 인한 누적 스트레스
        self.distress_effect_cooldown = 0                 # 이모지 반복 표시 간격

        # 성향 보정: 예민한 방문객은 진상에 더 크게 반응하고, 느긋한 방문객은 덜 흔들린다.
        self.irritability = random.uniform(0.75, 1.35)
        self.tolerance = random.uniform(0.70, 1.25)
        self.emotional_decay = random.uniform(0.004, 0.013)
        self.composure = random.uniform(0.9, 1.15)

        # 진상 행동 속성 (모든 손님이 관찰 중에 랜덤하게 진상 짓을 할 수 있음)
        self.misbehavior_type = None  # None 또는 현재 진행 중인 행동 ('phone', 'littering', 'loud')
        self.misbehavior_timer = 0  # 현재 행동의 경과 시간
        self.misbehavior_duration = 0  # 현재 행동의 지속 시간
        self.misbehavior_cooldown = 0  # 다음 행동까지의 대기 시간
        self.misbehavior_clicks = 0  # 현재 행동을 제지하기 위한 클릭 수
        self.misbehavior_max_clicks = 0  # 이번 행동을 제지하는 데 필요한 클릭 수
        self.trash_pile = []  # littering 시 쓰레기 위치 저장
        self.misbehavior_penalized = False  # 페널티 부과 여부

    def add_popup_effect(self, text, color=(235, 60, 60), duration=45, rise_speed=0.45):
        """방문객 위에 뜨는 감정 이펙트 추가"""
        self.popup_effects.append({
            'text': text,
            'color': color,
            'timer': 0,
            'duration': duration,
            'x_offset': random.randint(-8, 8),
            'y_offset': random.randint(-6, 2),
            'rise_speed': rise_speed,
        })

    def _start_new_misbehavior(self):
        """새로운 진상 행동 시작"""
        behavior_list = ['phone', 'touching', 'littering', 'loud']
        self.misbehavior_type = random.choice(behavior_list)
        self.misbehavior_timer = 0
        self.misbehavior_duration = random.randint(120, 240)  # 2~4초 지속
        self.misbehavior_clicks = 0
        self.misbehavior_max_clicks = random.randint(2, 4)  # 제지하는 데 필요한 클릭 수
        # 새 행동이 시작되면 이전에 이미 페널티가 부과되었다면 리셋
        # 그래야 동일한 손님이 반복적으로 행동할 때 다시 페널티를 적용할 수 있다.
        self.misbehavior_penalized = False
        if self.misbehavior_type == 'littering':
            self.trash_pile = []

    def _clamp(self, value, min_v, max_v):
        return max(min_v, min(max_v, value))

    def _room_attractiveness(self, room):
        # 장식이 많을수록 관찰 시간이 소폭 증가하도록 반영
        artifact_bonus = 1.15 if getattr(room, "artifact", None) else 0.72
        room_count = max(1, len(self.museum_rooms))
        spacious_bonus = 0.04 if room.rect.width >= (1280 // room_count) else 0.0
        return artifact_bonus + spacious_bonus

    def _get_room_stop_ratio(self, room_index):
        if room_index not in self.room_stop_bias:
            ratio = self.stop_bias + random.uniform(-0.22, 0.22)
            self.room_stop_bias[room_index] = self._clamp(ratio, 0.14, 0.86)
        return self.room_stop_bias[room_index]

    def _get_room_stop_x(self, room_index):
        if room_index < 0 or room_index >= len(self.museum_rooms):
            return None
        room = self.museum_rooms[room_index]
        room_left = room.rect.x
        left = room_left + 26
        right = room_left + room.rect.width - 26
        if right <= left:
            return room_left + room.rect.width * 0.5
        ratio = self._get_room_stop_ratio(room_index)
        return left + (right - left) * ratio

    def _set_observation_for_room(self, room_index):
        self.current_room_index = room_index
        self.target_room_index = None
        self.state = 'observing'
        self.observation_time = 0
        self.next_reposition_at = random.randint(55, 150)

        room = self.museum_rooms[room_index]
        attractiveness = self._room_attractiveness(room)
        base_time = random.randint(100, 220)
        time_scale = attractiveness * self.curiosity * self.patience
        self.max_observation_time = int(self._clamp(base_time * time_scale, 90, 460))
        self.visited_rooms.add(room_index)

    def _choose_next_room_index(self):
        next_idx = self.current_room_index + 1
        if next_idx >= len(self.museum_rooms):
            return None

        # 성향이 급한 관람객은 가끔 다음 방을 건너뛴다.
        if next_idx < len(self.museum_rooms) - 1:
            skip_chance = self._clamp(0.24 - (self.patience - 1.0) * 0.25, 0.05, 0.32)
            if random.random() < skip_chance:
                next_idx += 1
        return next_idx

    def _move_toward(self, target_x, move_speed):
        if target_x is None:
            return False
        distance = target_x - self.x
        if abs(distance) <= move_speed + 0.5:
            self.x = target_x
            return True
        self.x += move_speed if distance > 0 else -move_speed
        return False

    def _is_angry_expression(self):
        anger_threshold = max(26, int(46 / max(0.7, self.tolerance)))
        return self.distress_timer >= anger_threshold

    def _get_sprite_frames_for_state(self):
        if self.misbehavior_type is not None and self.misbehavior_clicks < self.misbehavior_max_clicks:
            behavior_frames = self.sprite_sets.get(self.misbehavior_type, [])
            if behavior_frames:
                return behavior_frames

        mood_key = 'angry_walk' if self._is_angry_expression() else 'normal_walk'
        return self.sprite_sets.get(mood_key, [])

    def _current_sprite_frame(self):
        frames = self._get_sprite_frames_for_state()
        if not frames:
            return None

        moving_states = {'entering', 'moving_to_room', 'repositioning', 'exiting'}
        active_misbehavior = self.misbehavior_type is not None and self.misbehavior_clicks < self.misbehavior_max_clicks
        if self.state in moving_states or active_misbehavior:
            walk_index = self.animation_frame % max(1, len(frames))
            return frames[walk_index]

        return frames[0]

    def _get_display_sprite(self):
        current_sprite = self._current_sprite_frame()
        if current_sprite is None:
            return None

        sprite_width = current_sprite.get_width()
        sprite_height = current_sprite.get_height()
        if sprite_width <= 0 or sprite_height <= 0:
            return current_sprite

        canvas_width = int(self.size * 1.4)
        canvas_height = int(self.size * 1.95)
        target_height = int(self.size * 1.7)
        scale = min(canvas_width / sprite_width, target_height / sprite_height)
        target_width = max(20, int(sprite_width * scale))
        target_height = max(28, int(sprite_height * scale))

        scaled_sprite = pygame.transform.smoothscale(current_sprite, (target_width, target_height))
        display_surface = pygame.Surface((canvas_width, canvas_height), pygame.SRCALPHA)
        dest_x = (canvas_width - target_width) // 2
        dest_y = canvas_height - target_height
        display_surface.blit(scaled_sprite, (dest_x, dest_y))
        return display_surface

    def get_screen_rect(self, camera_x=0):
        screen_x = self.x - camera_x
        current_sprite = self._get_display_sprite()
        if current_sprite:
            return current_sprite.get_rect(midbottom=(int(screen_x), int(self.y + self.size)))
        return pygame.Rect(int(screen_x - self.size), int(self.y - self.size), int(self.size * 2), int(self.size * 2))
    
    def update(self, camera_x, slow_factor=1.0):
        # 방문객 업데이트
        if self.exited:
            return

        if not self.museum_rooms:
            self.state = 'exiting'
            self.target_x = 1280 + 80

        # 속도는 성향 + 군집 영향 + 미세 노이즈를 합성
        speed_noise = math.sin((self.x * 0.05) + pygame.time.get_ticks() * 0.006) * (self.move_noise * 0.45)
        target_speed = max(0.55, self.base_speed * slow_factor + speed_noise)
        self.visual_speed += (target_speed - self.visual_speed) * 0.14
        self.speed = self.visual_speed
        active_misbehavior = self.misbehavior_type is not None and self.misbehavior_clicks < self.misbehavior_max_clicks

        # 행동 상태 머신 처리
        if self.state == 'entering':
            # 왼쪽에서 입장
            self.x += self.speed
            # 첫 번째 방의 문 위치를 목표로 설정
            if self.museum_rooms and len(self.museum_rooms) > 0:
                first_room = self.museum_rooms[0]
                door_x = first_room.rect.x + 10  # 문 통과 지점(좌측 문 안쪽)
                if self.x > door_x:
                    self.just_crossed_entry = True
                    self.target_room_index = 0
                    self.target_x = self._get_room_stop_x(0)
                    self.state = 'moving_to_room'

        elif self.state == 'moving_to_room' and self.target_room_index is not None:
            self.target_x = self._get_room_stop_x(self.target_room_index)
            arrived = self._move_toward(self.target_x, self.speed)
            if arrived:
                self._set_observation_for_room(self.target_room_index)
        
        # 특정 방 관찰 중
        elif self.state == 'observing' and 0 <= self.current_room_index < len(self.museum_rooms):
            if not active_misbehavior:
                self.observation_time += 1

            room = self.museum_rooms[self.current_room_index]
            attractiveness = self._room_attractiveness(room)
            if getattr(room, "artifact", None):
                base_gain = 0.55 / max(1, self.max_observation_time)
            else:
                base_gain = 0.12 / max(1, self.max_observation_time)
            happiness_gain = base_gain * attractiveness * self.composure
            self.happiness = min(1.0, self.happiness + happiness_gain)

            # === 랜덤 진상 행동 시스템 ===
            # 1. 진행 중인 행동이 있으면 계속 진행
            if self.misbehavior_type is not None:
                self.misbehavior_timer += 1
                # littering 행동 중 쓰레기 떨어뜨리기
                if self.misbehavior_type == 'littering' and random.random() < 0.02:
                    trash_x = self.x + random.randint(-20, 20)
                    trash_y = self.y + 20
                    self.trash_pile.append((trash_x, trash_y))
                
                # 행동 지속 시간이 끝나면 행동 종료 및 쿨다운 시작
            # 2. 진행 중인 행동이 없으면 쿨다운 감소
            elif self.misbehavior_cooldown > 0:
                self.misbehavior_cooldown -= 1
            # 3. 쿨다운이 0이고 행동이 없으면 새로운 행동 시작 확률 체크 (0.3%)
            elif random.random() < (0.003 * self.tolerance):
                self._start_new_misbehavior()

            # 관찰 중간에 작은 재배치를 수행해 멈추는 위치를 더 다양하게 만든다.
            if (not active_misbehavior) and self.observation_time >= self.next_reposition_at and self.observation_time < self.max_observation_time - 20:
                if random.random() < 0.42:
                    new_ratio = self._get_room_stop_ratio(self.current_room_index) + random.uniform(-0.18, 0.18)
                    self.room_stop_bias[self.current_room_index] = self._clamp(new_ratio, 0.12, 0.88)
                    self.target_room_index = self.current_room_index
                    self.state = 'repositioning'
                self.next_reposition_at += random.randint(60, 140)

            # 관찰 시간 끝나면 다음 방으로 이동하거나 퇴장
            if (not active_misbehavior) and self.observation_time >= self.max_observation_time:
                next_room_index = self._choose_next_room_index()
                if next_room_index is not None:
                    self.target_room_index = next_room_index
                    self.target_x = self._get_room_stop_x(next_room_index)
                    self.state = 'moving_to_room'
                else:
                    # 모든 방 관찰 완료 -> 나갈 준비
                    self.state = 'exiting'
                    self.target_x = max(1280 + 80, (self.museum_rooms[-1].rect.x + self.museum_rooms[-1].rect.width + 120) if self.museum_rooms else 1360)
                    self.visit_value = 0

        # 현재 방 안에서 자리 재배치
        elif self.state == 'repositioning' and self.target_room_index is not None:
            self.target_x = self._get_room_stop_x(self.target_room_index)
            arrived = self._move_toward(self.target_x, self.speed * 0.95)
            if arrived:
                self.state = 'observing'
                self.target_room_index = None

        # 나가는 중
        elif self.state == 'exiting' and self.target_x is not None:
            if self.x < self.target_x:
                self.x += self.speed * 1.5
            else:
                self.exited = True

        moving_states = {'entering', 'moving_to_room', 'repositioning', 'exiting'}
        active_misbehavior = self.misbehavior_type is not None and self.misbehavior_clicks < self.misbehavior_max_clicks
        if self.state in moving_states or active_misbehavior:
            frame_advance = max(0.06, self.speed / 20.0)
            self.animation_timer += frame_advance
            frame_count = max(1, len(self._get_sprite_frames_for_state()))
            self.animation_frame = int(self.animation_timer) % frame_count
        else:
            self.animation_timer = 0.0
            self.animation_frame = 0

        # 감정 이펙트 업데이트 및 자연 감소
        for effect in self.popup_effects[:]:
            effect['timer'] += 1
            effect['y_offset'] -= effect['rise_speed']
            if effect['timer'] >= effect['duration']:
                self.popup_effects.remove(effect)

        if self.distress_effect_cooldown > 0:
            self.distress_effect_cooldown -= 1
    
    def draw(self, screen, camera_x=0):
        if not self.exited:
            screen_x = self.x - camera_x
            # 사각형으로 그리기
            rect = self.get_screen_rect(camera_x)
            
            # 진상 행동 중이면 빨간색, 아니면 기본 색상
            current_sprite = self._get_display_sprite()
            if current_sprite:
                screen.blit(current_sprite, rect)
            else:
                draw_color = (200, 50, 50) if self.misbehavior_type is not None else self.color
                pygame.draw.rect(screen, draw_color, rect)
            
            # 행복도 표시 (위에 막대)
            bar_width = 30
            bar_height = 4
            bar_x = screen_x - bar_width // 2
            bar_y = rect.top - 10
            pygame.draw.rect(screen, (200, 200, 200), (bar_x, bar_y, bar_width, bar_height))
            pygame.draw.rect(screen, (100, 200, 100), (bar_x, bar_y, int(bar_width * self.happiness), bar_height))

            # 감정 이펙트: 화난 이모지/상태 표시가 위로 뜨며 페이드 아웃
            for effect in self.popup_effects:
                progress = effect['timer'] / max(1, effect['duration'])
                alpha = int(255 * max(0.0, 1.0 - progress))
                float_y = rect.top - 24 + effect['y_offset']
                float_x = screen_x + effect['x_offset']
                if alpha > 0:
                    icon_surface = pygame.Surface((34, 34), pygame.SRCALPHA)
                    center = (17, 17)
                    pygame.draw.circle(icon_surface, (*effect['color'][:3], alpha), center, 13)
                    pygame.draw.circle(icon_surface, (255, 255, 255, alpha), (12, 13), 2)
                    pygame.draw.circle(icon_surface, (255, 255, 255, alpha), (22, 13), 2)
                    pygame.draw.line(icon_surface, (255, 255, 255, alpha), (11, 11), (14, 9), 2)
                    pygame.draw.line(icon_surface, (255, 255, 255, alpha), (24, 9), (21, 11), 2)
                    pygame.draw.arc(icon_surface, (255, 255, 255, alpha), (10, 14, 14, 10), 0.1, 3.0, 2)
                    screen.blit(icon_surface, icon_surface.get_rect(center=(int(float_x), int(float_y))))
            
            # 진상 행동 시각화 (진행 중인 행동이 있을 때만)
            if self.misbehavior_type is not None and self.misbehavior_clicks < self.misbehavior_max_clicks:
                if self.misbehavior_type == 'phone':
                    # 전화 아이콘 (음표 같은 표시)
                    icon_y = rect.top - 18
                    pygame.draw.circle(screen, (255, 200, 0), (int(screen_x), int(icon_y)), 5)
                    pygame.draw.line(screen, (255, 200, 0), (int(screen_x)-3, int(icon_y)-3), (int(screen_x)+3, int(icon_y)+3), 2)
                elif self.misbehavior_type == 'littering':
                    # 쓰레기 표시
                    for trash_x, trash_y in self.trash_pile:
                        trash_screen_x = trash_x - camera_x
                        pygame.draw.rect(screen, (100, 100, 100), (int(trash_screen_x)-3, int(trash_y)-3, 6, 6))
                elif self.misbehavior_type == 'loud':
                    # 음성 아이콘 (느낌표)
                    icon_y = rect.top - 18
                    pygame.draw.circle(screen, (255, 100, 100), (int(screen_x), int(icon_y)), 4)
            
                # 클릭 필요 횟수 표시 (빨간 점)
                remaining_clicks = self.misbehavior_max_clicks - self.misbehavior_clicks
                for i in range(remaining_clicks):
                    dot_x = screen_x - 8 + i * 4
                    pygame.draw.circle(screen, (255, 0, 0), (int(dot_x), int(rect.bottom + 8)), 2)


class MuseumOperation:
    def __init__(self, screen_width, screen_height, font, small_font, museum_setup, starting_money=0, entry_fee=100, day=1):
        # 운영 모드 초기화
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.font = _resolve_font(font, 20) if isinstance(font, str) else font
        self.small_font = _resolve_font(small_font, 18) if isinstance(small_font, str) else small_font
        
        # museum_setup: the MuseumSetup instance from design mode
        self.museum_setup = museum_setup
        self.museum_rooms = museum_setup.rooms if museum_setup else []
        self.money = starting_money
        self.entry_fee = entry_fee
        # 시작 시 잔액을 저장하여 하루 정산 시 사용
        self.starting_money = starting_money
        self.day = max(1, int(day))
        self.visitors = []
        self.visitor_spawn_timer = 0
        # 스폰 간격을 랜덤화: 프레임 단위 (예: 0.5~2초 정도)
        self.visitor_spawn_min = 180
        self.visitor_spawn_max = 360
        self.visitor_spawn_interval = random.randint(self.visitor_spawn_min, self.visitor_spawn_max)
        self.max_active_visitors = max(3, min(8, len(self.museum_rooms) * 2 + 1))
        
        self.camera_x = 0
        self.camera_speed = 8
        # 운영 종료 플래그: 스폰을 중지하고 마지막 손님이 나갈 때까지 대기
        self.spawning_allowed = True
        self.day_ending = False
        
        # UI
        self.day_end_button_rect = None
        self.day_end_button_clicked = False
        # 하루 길이 (초) -> 프레임 단위로 계산
        self.day_length_seconds = 20
        self.day_length_frames = self.day_length_seconds * 60
        self.day_timer = 0
        
        # 입장료 설정 (플레이어가 설정 가능하게 나중에 확장)
        self.entry_fee = entry_fee  # 기본 입장료

        # 인기 통계: 방문 횟수와 행복도 합
        self.popularity_counts = {i: 0 for i in range(len(self.museum_rooms))}
        self.popularity_happiness = {i: 0.0 for i in range(len(self.museum_rooms))}
        self.popularity = 1.0

    def _update_popularity(self):
        permanent_appeal = max(0.0, float(getattr(self.museum_setup, 'decoration_appeal', 0.0)))
        artifact_rooms = sum(1 for room in self.museum_rooms if getattr(room, 'artifact', None))
        artifact_score = min(0.75, artifact_rooms * 0.18)
        museum_quality = 0.82 + permanent_appeal + artifact_score

        if self.visitors:
            avg_happiness = sum(visitor.happiness for visitor in self.visitors) / len(self.visitors)
        else:
            avg_happiness = 0.55
        happiness_score = 0.75 + avg_happiness * 0.45

        reputation_bonus = 0.0
        if hasattr(self.museum_setup, 'reputation'):
            reputation_bonus = min(0.55, max(0.0, (self.museum_setup.reputation - 1) * 0.06))

        penalty = 0.0
        overcrowding = max(0, len(self.visitors) - max(2, len(self.museum_rooms) * 2))
        penalty += overcrowding * 0.035

        for visitor in self.visitors:
            if visitor.misbehavior_type is None or visitor.misbehavior_clicks >= visitor.misbehavior_max_clicks:
                continue
            if visitor.misbehavior_timer <= 60 or getattr(visitor, 'misbehavior_penalized', False):
                continue

            affected = 0
            for other in self.visitors:
                if other is visitor:
                    continue
                if abs(other.x - visitor.x) < 140:
                    affected += 1
                    other.happiness = max(0.0, other.happiness - 0.08)
            penalty += 0.12 + 0.04 * affected
            visitor.misbehavior_penalized = True

        target_popularity = (museum_quality * happiness_score) + reputation_bonus - penalty
        target_popularity = max(0.2, min(3.0, target_popularity))
        self.popularity = (self.popularity * 0.92) + (target_popularity * 0.08)
        self.popularity = max(0.2, min(3.0, self.popularity))

    def update(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.camera_x -= self.camera_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.camera_x += self.camera_speed

        max_x = max(0, (self.museum_rooms[-1].rect.x + self.museum_rooms[-1].rect.width) - self.screen_width // 2) if self.museum_rooms else 0
        self.camera_x = max(0, min(self.camera_x, max_x))

        self._update_popularity()

        self.visitor_spawn_timer += 1
        popularity = max(0.45, min(1.35, getattr(self, 'popularity', 1.0)))
        spawn_threshold = max(120, int(self.visitor_spawn_interval / popularity))
        if self.spawning_allowed and len(self.visitors) < self.max_active_visitors and self.visitor_spawn_timer >= spawn_threshold:
            try:
                floor_line = self.museum_setup.base_y + self.museum_setup.room_height
                spawn_y = floor_line - 24
            except Exception:
                spawn_y = int(self.screen_height * 0.5)
            self.visitors.append(Visitor(-50, spawn_y, self.museum_setup, entry_fee=self.entry_fee))
            self.visitor_spawn_timer = 0
            self.visitor_spawn_interval = random.randint(self.visitor_spawn_min, self.visitor_spawn_max)

        for visitor in self.visitors[:]:
            slow_factor = 1.0
            for other in self.visitors:
                if other is visitor:
                    continue
                dx = other.x - visitor.x
                if 0 < dx < visitor.personal_space:
                    proximity_ratio = dx / max(1.0, float(visitor.personal_space))
                    candidate = max(0.35, proximity_ratio)
                    slow_factor = min(slow_factor, candidate)

            visitor.update(self.camera_x, slow_factor)

            nearby_disturbance = 0.0
            nearest_disturbance_type = None
            for other in self.visitors:
                if other is visitor:
                    continue
                if other.misbehavior_type is None or other.misbehavior_clicks >= other.misbehavior_max_clicks:
                    continue
                distance = abs(other.x - visitor.x)
                if distance < 160:
                    if other.misbehavior_type == 'loud':
                        weight = 1.45
                    elif other.misbehavior_type == 'touching':
                        weight = 1.3
                    elif other.misbehavior_type == 'littering':
                        weight = 1.25
                    else:
                        weight = 1.05
                    proximity_factor = max(0.2, 1.0 - (distance / 160.0))
                    nearby_disturbance += weight * proximity_factor
                    nearest_disturbance_type = other.misbehavior_type

            if nearby_disturbance > 0.0:
                visitor.distress_timer += 1
                distress_threshold = int(32 / max(0.7, visitor.tolerance))
                if visitor.distress_timer >= distress_threshold:
                    decay = 0.0015 * nearby_disturbance * visitor.irritability
                    visitor.happiness = max(0.0, visitor.happiness - decay)

                    if visitor.distress_effect_cooldown <= 0:
                        if nearby_disturbance >= 1.7 or nearest_disturbance_type == 'loud':
                            emoji = '??'
                            emoji_color = (220, 50, 50)
                        else:
                            emoji = '??'
                            emoji_color = (235, 70, 70)
                        visitor.add_popup_effect(emoji, color=emoji_color, duration=44, rise_speed=0.55)
                        visitor.distress_effect_cooldown = random.randint(70, 110)
            else:
                visitor.distress_timer = max(0, visitor.distress_timer - 2)

            if visitor.state == 'observing' and 0 <= visitor.current_room_index < len(self.museum_rooms):
                r_idx = visitor.current_room_index
                if r_idx not in visitor.popularity_recorded:
                    visitor.popularity_recorded.add(r_idx)
                    self.popularity_counts.setdefault(r_idx, 0)
                    self.popularity_happiness.setdefault(r_idx, 0.0)
                    self.popularity_counts[r_idx] += 1
                    self.popularity_happiness[r_idx] += visitor.happiness

            if visitor.just_crossed_entry and not visitor.paid:
                self.money += visitor.entry_cost
                visitor.paid = True
                visitor.just_crossed_entry = False

            if visitor.exited:
                try:
                    self.visitors.remove(visitor)
                except ValueError:
                    pass

        self.day_timer += 1
        if self.day_timer >= self.day_length_frames and not self.day_ending:
            self.spawning_allowed = False
            self.day_ending = True

        if self.day_ending and len(self.visitors) == 0:
            self.day_end_button_clicked = True

    def get_day_summary(self):
        """하루 정산 정보를 반환하고 명성 업데이트"""
        daily_profit = self.money - self.starting_money
        artifact_count = sum(1 for r in self.museum_rooms if getattr(r, 'artifact', None))
        
        # 명성 업데이트
        if self.museum_setup:
            self.museum_setup.cumulative_wealth += daily_profit
            self.museum_setup.cumulative_artifacts += artifact_count
            
            # 명성 계산: 누적 수익과 유물에 따라 레벨업
            # 기본: 10000원마다 명성 +1, 유물 5개마다 +1
            wealth_rep = max(0, self.museum_setup.cumulative_wealth // 10000)
            artifact_rep = max(0, self.museum_setup.cumulative_artifacts // 5)
            new_reputation = 1 + wealth_rep + artifact_rep
            self.museum_setup.reputation = max(self.museum_setup.reputation, new_reputation)
        
        return {'money': self.money, 'daily_profit': daily_profit, 'artifact_count': artifact_count}

    def _get_mood_percent(self):
        if self.visitors:
            average_happiness = sum(visitor.happiness for visitor in self.visitors) / len(self.visitors)
        else:
            average_happiness = 0.55
        return max(0, min(100, int(round(average_happiness * 100))))
    
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = event.pos
            
            # 진상 행동 중인 손님 클릭 감지 (제지 하기)
            for visitor in self.visitors:
                if visitor.misbehavior_type is not None and visitor.misbehavior_clicks < visitor.misbehavior_max_clicks:
                    hit_rect = visitor.get_screen_rect(self.camera_x).inflate(-24, -12)
                    if hit_rect.collidepoint(mouse_pos):
                        visitor.misbehavior_clicks += 1
                        if visitor.misbehavior_type == 'littering':
                            visitor.trash_pile.clear()
                        print(f"[DEBUG] Misbehavior clicked! Clicks: {visitor.misbehavior_clicks}/{visitor.misbehavior_max_clicks}")
                        # 클릭 횟수가 필요 횟수에 도달하면 현재 행동 즉시 종료
                        if visitor.misbehavior_clicks >= visitor.misbehavior_max_clicks:
                            visitor.misbehavior_type = None
                            visitor.misbehavior_cooldown = random.randint(60, 180)
                        return
            
            # 하루 종료 버튼 클릭
            if self.day_end_button_rect and self.day_end_button_rect.collidepoint(event.pos):
                self.day_end_button_clicked = True
                print("[DEBUG] Day end button clicked!")
    
    def draw(self, screen):
        # 시간에 따라 배경 색상 변경 (낮 -> 밤)
        day_progress = min(1.0, self.day_timer / max(1, self.day_length_frames))
        
        # 낮: 밝은 파란색, 밤: 어두운 네이비색
        day_color = (220, 240, 255)
        night_color = (20, 30, 60)
        
        bg_color = (
            int(day_color[0] + (night_color[0] - day_color[0]) * day_progress),
            int(day_color[1] + (night_color[1] - day_color[1]) * day_progress),
            int(day_color[2] + (night_color[2] - day_color[2]) * day_progress)
        )
        screen.fill(bg_color)
        _draw_sky_decorations(screen, self.screen_width, self.screen_height, day_progress)

        # 바닥 그리기 (설계 모드와 동일한 방식)
        ground_y = self.museum_setup.base_y + self.museum_setup.room_height
        ground_color = (180, 150, 100)
        pygame.draw.rect(screen, ground_color, (0, ground_y, self.screen_width, self.screen_height - ground_y))
        # 바닥 위의 경계선
        pygame.draw.line(screen, (150, 120, 80), (0, ground_y), (self.screen_width, ground_y), 3)

        # 박물관 방들을 그리기 (디자인 모드와 동일한 렌더링 사용)
        for room in self.museum_rooms:
            try:
                # room.draw expects (screen, camera_x, parent)
                room.draw(screen, self.camera_x, self.museum_setup)
                if getattr(room, "artifact", None):
                    artifact_data = self.museum_setup.artifact_inventory.get(room.artifact, {})
                    image_path = artifact_data.get("image_path", "") if isinstance(artifact_data, dict) else ""
                    artifact_image = self.museum_setup.load_artifact_image(image_path) if hasattr(self.museum_setup, "load_artifact_image") else None
                    slot_rect = room.get_slot_rect(self.camera_x)
                    pygame.draw.rect(screen, Setting.VINTAGE_PALETTE["paper_soft"], slot_rect, border_radius=10)
                    pygame.draw.rect(screen, Setting.VINTAGE_PALETTE["border"], slot_rect, 2, border_radius=10)
                    if artifact_image:
                        image_size = min(slot_rect.width - 12, slot_rect.height - 12, 132)
                        scaled_image = pygame.transform.scale(artifact_image, (image_size, image_size))
                        image_rect = scaled_image.get_rect(center=slot_rect.center)
                        screen.blit(scaled_image, image_rect)
            except Exception:
                # Fallback: basic rectangle if room.draw fails for any reason
                room_screen_rect = room.rect.move(-self.camera_x, 0)
                pygame.draw.rect(screen, (226, 214, 186), room_screen_rect)
                pygame.draw.rect(screen, (84, 68, 42), room_screen_rect, 3)
        
        # 방문객들 그리기 (방 위에 표시)
        for visitor in self.visitors:
            visitor.draw(screen, self.camera_x)
        
        # HUD: 돈, 일, 방문객 수 표시
        self._draw_hud(screen)
        
        # 하루 종료 버튼
        self._draw_day_end_button(screen)
    
    def _draw_hud(self, screen):
        # 우측 상단 HUD
        hud_rect = pygame.Rect(self.screen_width - 296, 16, 258, 154)
        pygame.draw.rect(screen, (0, 0, 0, 65), hud_rect.move(4, 4), border_radius=16)
        pygame.draw.rect(screen, (246, 241, 232), hud_rect, border_radius=16)
        pygame.draw.rect(screen, (122, 88, 55), hud_rect, 3, border_radius=16)
        pygame.draw.line(screen, (255, 255, 255), (hud_rect.x + 16, hud_rect.y + 12), (hud_rect.right - 16, hud_rect.y + 12), 1)

        title = self.small_font.render("운영 현황", True, (120, 90, 40))
        screen.blit(title, (hud_rect.x + 16, hud_rect.y + 12))

        hud_lines = [
            (f"Day  {self.day}", (70, 55, 35)),
            (f"Money  {self.money}", (176, 120, 35)),
            (f"Visitors  {len(self.visitors)}", (70, 55, 35)),
            (f"Popularity  {int(getattr(self, 'popularity', 1.0) * 100)}%", (70, 55, 35))
        ]

        base_y = hud_rect.y + 48
        for idx, (text, color) in enumerate(hud_lines):
            label = self.small_font.render(text, True, color)
            shadow = self.small_font.render(text, True, (255, 255, 255))
            screen.blit(shadow, (hud_rect.x + 18, base_y + idx * 22 + 1))
            screen.blit(label, (hud_rect.x + 17, base_y + idx * 22))
    
    def _draw_day_end_button(self, screen):
        button_width = 150
        button_height = 50
        button_x = self.screen_width - button_width - 20
        button_y = self.screen_height - button_height - 20
        self.day_end_button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
        
        # 버튼 드로우
        mouse_pos = pygame.mouse.get_pos()
        if self.day_end_button_rect.collidepoint(mouse_pos):
            button_color = (221, 179, 113)
            border_width = 3
        else:
            button_color = (213, 188, 145)
            border_width = 2
        
        pygame.draw.rect(screen, (0, 0, 0, 65), self.day_end_button_rect.move(4, 4), border_radius=12)
        pygame.draw.rect(screen, button_color, self.day_end_button_rect, border_radius=12)
        pygame.draw.rect(screen, (122, 88, 55), self.day_end_button_rect, border_width, border_radius=12)
        pygame.draw.line(screen, (255, 255, 255), (self.day_end_button_rect.x + 12, self.day_end_button_rect.y + 8), (self.day_end_button_rect.right - 12, self.day_end_button_rect.y + 8), 1)
        
        # 버튼 텍스트
        button_text = self.small_font.render("하루 종료", True, (80, 60, 30))
        text_rect = button_text.get_rect(center=self.day_end_button_rect.center)
        screen.blit(self.small_font.render("하루 종료", True, (255, 255, 255)), text_rect.move(1, 1))
        screen.blit(button_text, text_rect)

    def draw(self, screen):
        day_progress = min(1.0, self.day_timer / max(1, self.day_length_frames))
        day_color = (220, 240, 255)
        night_color = (20, 30, 60)

        bg_color = (
            int(day_color[0] + (night_color[0] - day_color[0]) * day_progress),
            int(day_color[1] + (night_color[1] - day_color[1]) * day_progress),
            int(day_color[2] + (night_color[2] - day_color[2]) * day_progress)
        )
        screen.fill(bg_color)
        _draw_sky_decorations(screen, self.screen_width, self.screen_height, day_progress)

        ground_y = self.museum_setup.base_y + self.museum_setup.room_height
        pygame.draw.rect(screen, (166, 136, 92), (0, ground_y, self.screen_width, self.screen_height - ground_y))
        pygame.draw.line(screen, (120, 91, 58), (0, ground_y), (self.screen_width, ground_y), 3)

        for room in self.museum_rooms:
            try:
                room.draw(screen, self.camera_x, self.museum_setup)
                if getattr(room, "artifact", None):
                    artifact_data = self.museum_setup.artifact_inventory.get(room.artifact, {})
                    image_path = artifact_data.get("image_path", "") if isinstance(artifact_data, dict) else ""
                    artifact_image = self.museum_setup.load_artifact_image(image_path) if hasattr(self.museum_setup, "load_artifact_image") else None
                    slot_rect = room.get_slot_rect(self.camera_x)
                    pygame.draw.rect(screen, Setting.VINTAGE_PALETTE["paper_soft"], slot_rect, border_radius=10)
                    pygame.draw.rect(screen, Setting.VINTAGE_PALETTE["border"], slot_rect, 2, border_radius=10)
                    if artifact_image:
                        image_size = min(slot_rect.width - 12, slot_rect.height - 12, 132)
                        scaled_image = pygame.transform.scale(artifact_image, (image_size, image_size))
                        image_rect = scaled_image.get_rect(center=slot_rect.center)
                        screen.blit(scaled_image, image_rect)
            except Exception:
                room_screen_rect = room.rect.move(-self.camera_x, 0)
                pygame.draw.rect(screen, (226, 214, 186), room_screen_rect)
                pygame.draw.rect(screen, (84, 68, 42), room_screen_rect, 3)

        for visitor in self.visitors:
            visitor.draw(screen, self.camera_x)

        self._draw_hud(screen)
        self._draw_day_end_button(screen)
        Setting._draw_vignette(screen, alpha=20)

    def _draw_hud(self, screen):
        palette = Setting.VINTAGE_PALETTE
        hud_rect = pygame.Rect(self.screen_width - 322, 18, 286, 180)
        Setting._draw_vintage_card(screen, hud_rect, fill=palette["paper"], accent=palette["border"], radius=18)

        badge_rect = pygame.Rect(hud_rect.x + 18, hud_rect.y + 14, 112, 24)
        pygame.draw.rect(screen, palette["panel_deep"], badge_rect, border_radius=12)
        badge = self.small_font.render("OPEN TODAY", True, (248, 241, 227))
        screen.blit(badge, badge.get_rect(center=badge_rect.center))

        title = self.font.render("Museum Floor", True, palette["text"])
        screen.blit(title, (hud_rect.x + 18, hud_rect.y + 42))

        labels = [
            ("Day", str(self.day)),
            ("Funds", f"{self.money} G"),
            ("Visitors", str(len(self.visitors))),
            ("Mood", f"{self._get_mood_percent()}%"),
        ]

        for idx, (label, value) in enumerate(labels):
            Setting._draw_labeled_value(
                screen,
                self.small_font,
                self.small_font,
                label,
                value,
                pygame.Rect(hud_rect.x + 18, hud_rect.y + 78 + idx * 22, hud_rect.w - 36, 22),
                accent=palette["gold"],
            )

    def _draw_day_end_button(self, screen):
        palette = Setting.VINTAGE_PALETTE
        button_width = 190
        button_height = 58
        button_x = self.screen_width - button_width - 28
        button_y = self.screen_height - button_height - 26
        self.day_end_button_rect = pygame.Rect(button_x, button_y, button_width, button_height)

        mouse_pos = pygame.mouse.get_pos()
        if self.day_end_button_rect.collidepoint(mouse_pos):
            button_color = palette["gold_bright"]
            border_width = 3
        else:
            button_color = palette["gold"]
            border_width = 2

        pygame.draw.rect(screen, (0, 0, 0, 70), self.day_end_button_rect.move(4, 5), border_radius=14)
        pygame.draw.rect(screen, button_color, self.day_end_button_rect, border_radius=14)
        pygame.draw.rect(screen, palette["border"], self.day_end_button_rect, border_width, border_radius=14)
        pygame.draw.line(
            screen,
            (255, 248, 230),
            (self.day_end_button_rect.x + 14, self.day_end_button_rect.y + 10),
            (self.day_end_button_rect.right - 14, self.day_end_button_rect.y + 10),
            1,
        )

        button_text = self.small_font.render("Close Day", True, palette["text"])
        text_rect = button_text.get_rect(center=self.day_end_button_rect.center)
        screen.blit(self.small_font.render("Close Day", True, (255, 248, 230)), text_rect.move(1, 1))
        screen.blit(button_text, text_rect)
