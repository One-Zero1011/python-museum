import pygame
import csv
import os
import math

pygame.init()


def _resolve_font(font, size=None):
    # 문자열 경로, 이미 만들어진 Font 객체, 기타 값 모두를 안전하게 처리한다.
    if isinstance(font, pygame.font.Font):
        return font
    if isinstance(font, str):
        if size is None:
            raise ValueError("폰트 경로가 문자열이면 size도 함께 제공해야 합니다.")
        return pygame.font.Font(font, size)
    return font


def _draw_icon(surface, action, center, size):
    # 간단한 아이콘을 그려준다. action: 'position','rotate','size','delete'
    cx, cy = int(center[0]), int(center[1])
    s = max(6, int(size))
    # draw on surface directly using primitives
    if action == "position":
        # crosshair
        pygame.draw.line(surface, (80, 60, 40), (cx - s//2, cy), (cx + s//2, cy), 2)
        pygame.draw.line(surface, (80, 60, 40), (cx, cy - s//2), (cx, cy + s//2), 2)
        pygame.draw.circle(surface, (200, 180, 150), (cx, cy), s//4)
        pygame.draw.circle(surface, (80, 60, 40), (cx, cy), s//4, 1)
    elif action == "rotate":
        # curved arrow (approx)
        pygame.draw.arc(surface, (80, 60, 40), (cx - s//2, cy - s//2, s, s), 3.14, 5.0, 2)
        # arrowhead
        ah = [(cx + s//2 - 2, cy - 2), (cx + s//2 + 2, cy + 2), (cx + s//2 - 6, cy + 2)]
        pygame.draw.polygon(surface, (80, 60, 40), ah)
    elif action == "size":
        # diagonal double arrows
        pygame.draw.line(surface, (80, 60, 40), (cx - s//2, cy - s//2), (cx + s//2, cy + s//2), 2)
        pygame.draw.line(surface, (80, 60, 40), (cx - s//2+4, cy - s//2), (cx - s//2, cy - s//2+4), 2)
        pygame.draw.line(surface, (80, 60, 40), (cx + s//2-4, cy + s//2), (cx + s//2, cy + s//2-4), 2)
        pygame.draw.line(surface, (80, 60, 40), (cx + s//2, cy - s//2), (cx - s//2, cy + s//2), 2)
    elif action == "delete":
        # trash can: rectangle + lid
        w = s*3//4
        h = s*3//4
        rect = pygame.Rect(cx - w//2, cy - h//2 + 3, w, h-6)
        pygame.draw.rect(surface, (200, 180, 150), rect)
        pygame.draw.rect(surface, (80, 60, 40), rect, 1)
        lid = [(cx - w//2 - 2, cy - h//2 + 2), (cx + w//2 + 2, cy - h//2 + 2), (cx + w//2, cy - h//2 - 4), (cx - w//2, cy - h//2 - 4)]
        pygame.draw.polygon(surface, (80, 60, 40), lid)
    else:
        # fallback: small dot
        pygame.draw.circle(surface, (80, 60, 40), (cx, cy), max(2, s//6))


def _polar_point(center, angle_degrees, radius):
    # 중심점에서 각도와 반지름으로 좌표를 계산한다.
    angle_radians = math.radians(angle_degrees)
    return (
        int(center[0] + math.cos(angle_radians) * radius),
        int(center[1] + math.sin(angle_radians) * radius),
    )


def _angle_from_center(center, point):
    # 중심점 기준으로 포인트의 각도를 구한다.
    return (math.degrees(math.atan2(point[1] - center[1], point[0] - center[0])) + 360) % 360


def _draw_panel(surface, rect, fill_color, border_color, border_width=2, radius=10, shadow_offset=(4, 4), shadow_alpha=70):
    # 버튼/카드에 공통으로 쓰는 입체 패널 렌더링
    shadow_surface = pygame.Surface((rect.width + shadow_offset[0] * 2, rect.height + shadow_offset[1] * 2), pygame.SRCALPHA)
    shadow_rect = pygame.Rect(shadow_offset[0], shadow_offset[1], rect.width, rect.height)
    pygame.draw.rect(shadow_surface, (0, 0, 0, shadow_alpha), shadow_rect, border_radius=radius)
    surface.blit(shadow_surface, (rect.x - shadow_offset[0], rect.y - shadow_offset[1]))

    pygame.draw.rect(surface, fill_color, rect, border_radius=radius)
    pygame.draw.rect(surface, border_color, rect, border_width, border_radius=radius)
    pygame.draw.line(surface, (255, 255, 255, 90), (rect.x + radius, rect.y + 2), (rect.right - radius, rect.y + 2), 1)


VINTAGE_PALETTE = {
    "bg_top": (244, 233, 214),
    "bg_bottom": (222, 205, 180),
    "paper": (249, 243, 231),
    "paper_soft": (239, 228, 208),
    "panel": (236, 221, 196),
    "panel_deep": (214, 188, 149),
    "border": (122, 88, 55),
    "border_soft": (165, 127, 86),
    "shadow": (63, 42, 23),
    "text": (67, 47, 30),
    "muted": (121, 96, 68),
    "gold": (190, 141, 76),
    "gold_bright": (221, 179, 113),
    "green": (95, 122, 93),
    "red": (146, 82, 69),
}


def _draw_vignette(surface, alpha=36):
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill((26, 16, 10, 0))
    width, height = surface.get_size()
    for i in range(14):
        padding = i * 10
        pygame.draw.rect(
            overlay,
            (34, 22, 14, max(0, alpha - i * 2)),
            pygame.Rect(padding, padding, width - padding * 2, height - padding * 2),
            width=18,
            border_radius=24,
        )
    surface.blit(overlay, (0, 0))


def _draw_vintage_card(surface, rect, fill=None, accent=None, radius=16, shadow_alpha=88):
    fill_color = fill or VINTAGE_PALETTE["paper"]
    accent_color = accent or VINTAGE_PALETTE["border"]
    _draw_panel(
        surface,
        rect,
        fill_color,
        accent_color,
        border_width=3,
        radius=radius,
        shadow_offset=(6, 8),
        shadow_alpha=shadow_alpha,
    )
    inner = rect.inflate(-12, -12)
    pygame.draw.rect(surface, (255, 250, 244), inner, 1, border_radius=max(8, radius - 5))
    band_rect = pygame.Rect(rect.x + 10, rect.y + 10, rect.width - 20, max(18, rect.height // 6))
    band_surface = pygame.Surface((band_rect.width, band_rect.height), pygame.SRCALPHA)
    band_surface.fill((*VINTAGE_PALETTE["gold_bright"], 50))
    surface.blit(band_surface, band_rect.topleft)


def _draw_labeled_value(surface, label_font, value_font, label, value, rect, accent=None, align="left"):
    accent_color = accent or VINTAGE_PALETTE["gold"]
    label_surface = label_font.render(label, True, VINTAGE_PALETTE["muted"])
    value_surface = value_font.render(value, True, accent_color)
    if align == "center":
        label_rect = label_surface.get_rect(midtop=(rect.centerx, rect.y))
        value_rect = value_surface.get_rect(midtop=(rect.centerx, label_rect.bottom + 6))
    else:
        label_rect = label_surface.get_rect(midleft=(rect.x, rect.centery))
        value_rect = value_surface.get_rect(midright=(rect.right, rect.centery))
    surface.blit(label_surface, label_rect)
    surface.blit(value_surface, value_rect)


def _draw_parchment_background(surface, rect, top_color=None, bottom_color=None):
    top = top_color or VINTAGE_PALETTE["bg_top"]
    bottom = bottom_color or VINTAGE_PALETTE["bg_bottom"]
    for y in range(rect.height):
        t = y / max(1, rect.height - 1)
        color = (
            int(top[0] + (bottom[0] - top[0]) * t),
            int(top[1] + (bottom[1] - top[1]) * t),
            int(top[2] + (bottom[2] - top[2]) * t),
        )
        pygame.draw.line(surface, color, (rect.x, rect.y + y), (rect.right, rect.y + y))


def _draw_sky_decorations(surface, width, height, day_progress=0.0):
    # 하늘에 구름, 태양, 작은 새를 넣어 배경을 덜 비워 보이게 한다.
    sky_top = (220, 238, 255)
    sky_bottom = (188, 224, 248)
    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    tick = pygame.time.get_ticks() * 0.00018

    def smoothstep(value):
        value = max(0.0, min(1.0, value))
        return value * value * (3.0 - 2.0 * value)

    blend = smoothstep(day_progress)

    for y in range(height):
        t = y / max(1, height)
        color = (
            int((sky_top[0] + (sky_bottom[0] - sky_top[0]) * t) + (18 * blend)),
            int((sky_top[1] + (sky_bottom[1] - sky_top[1]) * t) - (8 * blend)),
            int((sky_top[2] + (sky_bottom[2] - sky_top[2]) * t) - (14 * blend)),
        )
        pygame.draw.line(overlay, color, (0, y), (width, y))

    # 부드러운 구름
    cloud_positions = [(120, 70, 1.0), (310, 55, 0.85), (560, 92, 1.15), (820, 62, 0.9), (1080, 88, 1.05)]
    for cx, cy, scale in cloud_positions:
        alpha = 105
        cloud_color = (255, 255, 255, alpha)
        drift = tick * (10 + (1.0 - scale) * 4)
        cloud_x = (cx + drift) % (width + 180) - 90
        for ox, oy, r in [(-28, 4, 20), (-6, -8, 26), (18, 2, 22), (40, 6, 17)]:
            pygame.draw.circle(overlay, cloud_color, (int(cloud_x + ox * scale), int(cy + oy * scale)), int(r * scale))
        pygame.draw.ellipse(overlay, cloud_color, pygame.Rect(int(cloud_x - 44 * scale), int(cy - 10 * scale), int(92 * scale), int(36 * scale)))

    # 태양 / 달 위치
    if day_progress < 0.45:
        sun_x = int(980 - day_progress * 120)
        sun_y = int(84 + day_progress * 20)
        pygame.draw.circle(overlay, (255, 214, 110, 230), (sun_x, sun_y), 30)
        pygame.draw.circle(overlay, (255, 238, 180, 80), (sun_x, sun_y), 50)
    else:
        moon_x = int(1020 - (day_progress - 0.45) * 220)
        moon_y = int(88 + (day_progress - 0.45) * 14)
        pygame.draw.circle(overlay, (245, 245, 255, 220), (moon_x, moon_y), 22)
        pygame.draw.circle(overlay, (210, 220, 245, 90), (moon_x, moon_y), 38)

    # 새 몇 마리
    bird_color = (90, 110, 130, 140)
    for bx, by in [(420, 52), (455, 48), (780, 66)]:
        pygame.draw.arc(overlay, bird_color, (bx, by, 18, 10), 3.5, 5.8, 2)
        pygame.draw.arc(overlay, bird_color, (bx + 12, by, 18, 10), 3.5, 5.8, 2)

    surface.blit(overlay, (0, 0))

#-- 버튼 클래스 정의
# button = Button(x, y, width, height, text, font, text_color, text_trans, button_color, border_color, border_width, hover_color)
class BorderButton:
    def __init__(self, x, y, width, height, text, font, text_color, text_trans, button_color, border_color, border_width, hover_color):
        # 테두리가 있는 버튼의 위치, 크기, 색상, 텍스트 정보를 저장한다.
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.text_color = text_color
        self.text_trans = text_trans
        self.button_color = button_color
        self.border_color = border_color
        self.border_width = border_width
        self.hover_color = hover_color
    
    def draw(self, surface):
        # 마우스가 올라가 있으면 hover 색상으로, 아니면 기본 색상으로 그린다.
        mouse_pos = pygame.mouse.get_pos()
        is_hovered = self.rect.collidepoint(mouse_pos)
        fill_color = self.hover_color if is_hovered else self.button_color
        _draw_panel(surface, self.rect, fill_color, self.border_color, border_width=max(1, self.border_width), radius=8, shadow_offset=(3, 3), shadow_alpha=60)

        text_surface = self.font.render(self.text, True, self.text_color)

        if self.text_trans == "center":
            text_rect = text_surface.get_rect(center=(self.rect.centerx, self.rect.centery + (1 if is_hovered else 0)))
        elif self.text_trans == "topleft":
            text_rect = text_surface.get_rect(topleft=self.rect.topleft)
        elif self.text_trans == "topright":
            text_rect = text_surface.get_rect(topright=self.rect.topright)
        elif self.text_trans == "bottomleft":
            text_rect = text_surface.get_rect(bottomleft=self.rect.bottomleft)
        elif self.text_trans == "bottomright":
            text_rect = text_surface.get_rect(bottomright=self.rect.bottomright)
        elif self.text_trans == "midtop":
            text_rect = text_surface.get_rect(midtop=self.rect.midtop)
        elif self.text_trans == "midbottom":
            text_rect = text_surface.get_rect(midbottom=self.rect.midbottom)
        elif self.text_trans == "midleft":
            text_rect = text_surface.get_rect(midleft=self.rect.midleft)
        elif self.text_trans == "midright":
            text_rect = text_surface.get_rect(midright=self.rect.midright)
        else:
            text_rect = text_surface.get_rect(center=self.rect.center)

        shadow_text = self.font.render(self.text, True, (0, 0, 0))
        surface.blit(shadow_text, text_rect.move(1, 1))
        surface.blit(text_surface, text_rect)

    def is_clicked(self, event):
        # 왼쪽 마우스 버튼으로 클릭했을 때 버튼 영역 안이면 True를 반환한다.
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False
    


class Button:
    def __init__(self, x, y, width, height, text, font, text_color,text_trans, button_color, hover_color):
        # 테두리 없는 일반 버튼의 기본 정보를 저장한다.
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.text_color = text_color
        self.text_trans = text_trans
        self.button_color = button_color
        self.hover_color = hover_color
    
    def draw(self, surface):
        # 일반 버튼도 마우스 위치에 따라 색상을 바꿔준다.
        mouse_pos = pygame.mouse.get_pos()
        is_hovered = self.rect.collidepoint(mouse_pos)
        fill_color = self.hover_color if is_hovered else self.button_color
        _draw_panel(surface, self.rect, fill_color, (115, 95, 60), border_width=2, radius=8, shadow_offset=(3, 3), shadow_alpha=50)

        # 버튼 중앙 또는 모서리에 텍스트를 배치한다.
        text_surface = self.font.render(self.text, True, self.text_color)

        if self.text_trans == "center":
            text_rect = text_surface.get_rect(center=(self.rect.centerx, self.rect.centery + (1 if is_hovered else 0)))
        elif self.text_trans == "topleft":
            text_rect = text_surface.get_rect(topleft=self.rect.topleft)
        elif self.text_trans == "topright":
            text_rect = text_surface.get_rect(topright=self.rect.topright)
        elif self.text_trans == "bottomleft":
            text_rect = text_surface.get_rect(bottomleft=self.rect.bottomleft)
        elif self.text_trans == "bottomright":
            text_rect = text_surface.get_rect(bottomright=self.rect.bottomright)
        elif self.text_trans == "midtop":
            text_rect = text_surface.get_rect(midtop=self.rect.midtop)
        elif self.text_trans == "midbottom":
            text_rect = text_surface.get_rect(midbottom=self.rect.midbottom)
        elif self.text_trans == "midleft":
            text_rect = text_surface.get_rect(midleft=self.rect.midleft)
        elif self.text_trans == "midright":
            text_rect = text_surface.get_rect(midright=self.rect.midright)
        else:
            text_rect = text_surface.get_rect(center=self.rect.center)

        shadow_text = self.font.render(self.text, True, (0, 0, 0))
        surface.blit(shadow_text, text_rect.move(1, 1))
        surface.blit(text_surface, text_rect)
    
    def is_clicked(self, event):
        # 좌클릭이 버튼 내부에서 발생했는지 확인한다.
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False
    


class Text:
    def __init__(self, x, y,size, text, font, color, text_trans, antiAlias):
        # 화면에 표시할 텍스트의 위치, 글꼴, 색상과 정렬 방식을 저장한다.
        self.x = x
        self.y = y
        self.text = text
        self.font = _resolve_font(font, size)
        self.color = color
        self.text_trans = text_trans
        self.size = size
        self.antiAlias = antiAlias
        
    def draw(self, surface):
        # 주어진 정렬 방식에 맞춰 텍스트를 화면에 출력한다.
        text_surface = self.font.render(self.text, self.antiAlias, self.color)
        text_rect = text_surface.get_rect()
        if self.text_trans == "center":
            text_rect.center = (self.x, self.y)
        elif self.text_trans == "topleft":
            text_rect.topleft = (self.x, self.y)
        elif self.text_trans == "topright":
            text_rect.topright = (self.x, self.y)
        elif self.text_trans == "bottomleft":
            text_rect.bottomleft = (self.x, self.y)
        elif self.text_trans == "bottomright":
            text_rect.bottomright = (self.x, self.y)
        elif self.text_trans == "midtop":
            text_rect.midtop = (self.x, self.y)
        elif self.text_trans == "midbottom":
            text_rect.midbottom = (self.x, self.y)
        elif self.text_trans == "midleft":
            text_rect.midleft = (self.x, self.y)
        elif self.text_trans == "midright":
            text_rect.midright = (self.x, self.y)
            
        surface.blit(text_surface, text_rect)



class DialogueManager:
    def __init__(self, csv_path, font=None):
        # CSV 파일을 읽어 대화 내용과 필요한 이미지를 관리한다.
        self.dialogues = []
        self.current_index = 0
        self.is_active = False  # 현재 대화창이 켜져 있는지 확인
        self.images = {}        # 이미지 캐시 (한 번 로드한 건 저장)
        self.font = font
        
        self.load_csv(csv_path)

    def set_font(self, font):
        # 대화창에서 사용할 폰트를 설정한다.
        self.font = _resolve_font(font, 25)

    def load_csv(self, path):
        # CSV의 각 줄을 대화 데이터로 읽고, 이미지가 있으면 미리 로드한다.
        try:
            with open(path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.dialogues.append(row)
                    # 이미지 미리 로드
                    img_path = row['image_path']
                    if img_path and img_path not in self.images:
                        try:
                            self.images[img_path] = pygame.image.load(img_path).convert_alpha()
                        except:
                            print(f"이미지 로드 실패: {img_path}. 대화창에 사각형으로 표시됩니다.")
                            self.images[img_path] = None # 이미지 없으면 None 유지
        except FileNotFoundError:
            print("CSV 파일이 없습니다! 기본 사각형 모드로 작동합니다.")

    def start_dialogue(self):
        # 대화의 첫 줄부터 시작한다.
        self.is_active = True
        self.current_index = 0

    def next_line(self):
        # 다음 대사로 넘기고, 마지막이면 대화를 종료한다.
        if self.current_index < len(self.dialogues) - 1:
            self.current_index += 1
        else:
            self.is_active = False # 대화 끝

    def get_current_data(self):
        # 현재 대사에 필요한 텍스트, 이미지, 진행 조건을 묶어서 돌려준다.
        if self.is_active and self.current_index < len(self.dialogues):
            line = self.dialogues[self.current_index]
            return {
                "text": f"[{line['name']}]\n\n{line['text']}",
                "image": self.images.get(line['image_path']),
                "font": self.font,
                "advance_type": line.get("advance_type", "space"),
                "advance_value": line.get("advance_value", "")
            }
        return None

    def get_current_row(self):
        # 현재 CSV 행 원본이 필요할 때 사용한다.
        if self.is_active and self.current_index < len(self.dialogues):
            return self.dialogues[self.current_index]
        return None
    


class DialogueBox:
    def __init__(self, x, y, width, height, npc_size=(300, 300), font=None):
        # 대화창 전체 위치와 크기, NPC 크기, 기본 폰트를 설정한다.
        self.rect = pygame.Rect(x, y, width, height)
        
        # NPC 이미지는 대화창 왼쪽에 크게 배치한다.
        self.npc_size = npc_size
        
        # 기본 한글 폰트를 사용하고, 필요하면 외부 폰트로 바꿀 수 있다.
        self.font = _resolve_font(font, 25) if font else pygame.font.SysFont("malgungothic", 25, bold=True)
        
        # 이미지가 없을 때 사용할 기본 색상
        self.bg_color = (255, 230, 200)   # 베이지색 톤
        self.border_color = (150, 100, 50)
        self.text_color = (80, 50, 20)     # 진한 브라운

    def set_font(self, font):
        # 대화 UI에서 사용할 폰트를 변경한다.
        self.font = _resolve_font(font, 25)

    def _wrap_text(self, text, font, max_width):
        # 글자가 박스를 넘지 않도록 한 글자씩 줄바꿈을 계산한다.
        lines = []
        for paragraph in text.split("\n"):
            if not paragraph:
                lines.append("")
                continue

            current_line = ""
            for character in paragraph:
                test_line = current_line + character
                if font.size(test_line)[0] <= max_width:
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line)
                    current_line = character

            if current_line:
                lines.append(current_line)

        return lines

    def draw(self, screen, text, npc_image=None, box_image=None, font=None):
        # 1) 대화창 배경 먼저 그리기
        if box_image:
            # 이미지 배경이 있으면 지정된 크기로 늘려서 출력한다.
            scaled_box = pygame.transform.scale(box_image, (self.rect.width, self.rect.height))
            screen.blit(scaled_box, (self.rect.x, self.rect.y))
        else:
            # 배경 이미지가 없으면 색상 사각형으로 처리한다.
            _draw_vintage_card(screen, self.rect, fill=VINTAGE_PALETTE["paper"], accent=VINTAGE_PALETTE["border"], radius=18)

        # 2) NPC 이미지를 왼쪽에 배치한다.
        npc_x = self.rect.x + 10
        # NPC가 대화창 위로 살짝 올라오도록 아래쪽 기준으로 배치한다.
        npc_y = self.rect.bottom - self.npc_size[1]
        
        npc_rect = pygame.Rect(npc_x, npc_y, self.npc_size[0], self.npc_size[1])

        if npc_image:
            # NPC 이미지가 있으면 지정 크기로 맞춘 뒤 출력한다.
            scaled_npc = pygame.transform.scale(npc_image, self.npc_size)
            screen.blit(scaled_npc, (npc_x, npc_y))
        else:
            # 이미지가 없으면 임시 사각형으로 표시한다.
            pygame.draw.rect(screen, (80, 80, 80), npc_rect)
            pygame.draw.rect(screen, self.border_color, npc_rect, 2)

        # 3) 텍스트를 NPC 오른쪽에 배치한다.
        text_x = npc_x + self.npc_size[0] + 20
        text_y = self.rect.y + 20
        active_font = _resolve_font(font, 25) if font else self.font
        max_text_width = self.rect.right - text_x - 20
        wrapped_lines = self._wrap_text(text, active_font, max_text_width)
        line_height = active_font.get_linesize()
        badge_rect = pygame.Rect(text_x, self.rect.y + 16, 170, 24)
        pygame.draw.rect(screen, VINTAGE_PALETTE["panel_deep"], badge_rect, border_radius=12)
        badge_text = self.font.render("CURATOR NOTE", True, (249, 244, 237))
        screen.blit(badge_text, badge_text.get_rect(center=badge_rect.center))
        text_y += 26

        for index, line in enumerate(wrapped_lines):
            text_surface = active_font.render(line, True, VINTAGE_PALETTE["text"])
            screen.blit(text_surface, (text_x, text_y + index * line_height))


class DialogueBox:
    def __init__(self, x, y, width, height, npc_size=(300, 300), font=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.npc_size = npc_size
        self.font = _resolve_font(font, 25) if font else pygame.font.SysFont("malgungothic", 25, bold=True)
        self.bg_color = (255, 230, 200)
        self.border_color = (150, 100, 50)
        self.text_color = (80, 50, 20)
        self.current_pages = []
        self.current_page_index = 0
        self._layout_cache_key = None

    def set_font(self, font):
        self.font = _resolve_font(font, 25)
        self._layout_cache_key = None

    def _wrap_text(self, text, font, max_width):
        lines = []
        for paragraph in text.split("\n"):
            if not paragraph:
                lines.append("")
                continue

            words = paragraph.split(" ")
            current_line = ""
            for word in words:
                candidate = word if not current_line else f"{current_line} {word}"
                if font.size(candidate)[0] <= max_width:
                    current_line = candidate
                    continue

                if current_line:
                    lines.append(current_line)
                    current_line = ""

                if font.size(word)[0] <= max_width:
                    current_line = word
                    continue

                fragment = ""
                for character in word:
                    test_fragment = fragment + character
                    if font.size(test_fragment)[0] <= max_width:
                        fragment = test_fragment
                    else:
                        if fragment:
                            lines.append(fragment)
                        fragment = character
                current_line = fragment

            if current_line or not words:
                lines.append(current_line)

        return lines

    def _paginate_lines(self, wrapped_lines, max_lines):
        if max_lines <= 0:
            return [wrapped_lines or [""]]

        pages = []
        current_page = []
        for line in wrapped_lines:
            current_page.append(line)
            if len(current_page) >= max_lines:
                pages.append(current_page)
                current_page = []

        if current_page or not pages:
            pages.append(current_page if current_page else [""])
        return pages

    def _ensure_layout(self, text, font, text_rect, line_height):
        max_lines = max(1, text_rect.height // max(1, line_height))
        cache_key = (text, id(font), text_rect.width, text_rect.height, max_lines)
        if cache_key == self._layout_cache_key:
            return

        wrapped_lines = self._wrap_text(text, font, text_rect.width)
        self.current_pages = self._paginate_lines(wrapped_lines, max_lines)
        self.current_page_index = 0
        self._layout_cache_key = cache_key

    def has_more_pages(self):
        return self.current_page_index < max(0, len(self.current_pages) - 1)

    def advance_page(self):
        if self.has_more_pages():
            self.current_page_index += 1
            return True
        return False

    def draw(self, screen, text, npc_image=None, box_image=None, font=None):
        if box_image:
            scaled_box = pygame.transform.scale(box_image, (self.rect.width, self.rect.height))
            screen.blit(scaled_box, (self.rect.x, self.rect.y))
        else:
            _draw_vintage_card(screen, self.rect, fill=VINTAGE_PALETTE["paper"], accent=VINTAGE_PALETTE["border"], radius=18)

        npc_x = self.rect.x + 10
        npc_y = self.rect.bottom - self.npc_size[1]
        npc_rect = pygame.Rect(npc_x, npc_y, self.npc_size[0], self.npc_size[1])

        if npc_image:
            scaled_npc = pygame.transform.scale(npc_image, self.npc_size)
            screen.blit(scaled_npc, (npc_x, npc_y))
        else:
            pygame.draw.rect(screen, (80, 80, 80), npc_rect)
            pygame.draw.rect(screen, self.border_color, npc_rect, 2)

        text_x = npc_x + self.npc_size[0] + 20
        text_y = self.rect.y + 20
        active_font = _resolve_font(font, 25) if font else self.font
        line_height = active_font.get_linesize()
        badge_rect = pygame.Rect(text_x, self.rect.y + 16, 170, 24)
        pygame.draw.rect(screen, VINTAGE_PALETTE["panel_deep"], badge_rect, border_radius=12)
        badge_text = self.font.render("CURATOR NOTE", True, (249, 244, 237))
        screen.blit(badge_text, badge_text.get_rect(center=badge_rect.center))
        text_y += 34

        text_rect = pygame.Rect(
            text_x,
            text_y,
            self.rect.right - text_x - 20,
            self.rect.bottom - text_y - 20,
        )
        self._ensure_layout(text, active_font, text_rect, line_height)
        current_lines = self.current_pages[self.current_page_index] if self.current_pages else [""]

        for index, line in enumerate(current_lines):
            text_surface = active_font.render(line, True, VINTAGE_PALETTE["text"])
            screen.blit(text_surface, (text_x, text_y + index * line_height))

        if self.has_more_pages():
            indicator = self.font.render("▼", True, VINTAGE_PALETTE["gold"])
            indicator_rect = indicator.get_rect(bottomright=(self.rect.right - 18, self.rect.bottom - 10))
            screen.blit(indicator, indicator_rect)


class MessageBox:
    def __init__(self, title, message, buttons=None, font=None, width=400, height=200):
        # 모달 알림창의 기본 정보를 저장한다.
        # buttons: ["확인"], ["예", "아니오"], ["네", "아니오"] 등 선택 가능
        # 기본값은 ["확인"] 버튼만 있는 단순 알림창
        self.title = title
        self.message = message
        self.buttons = buttons if buttons else ["확인"]
        self.is_active = False
        self.selected_button = -1  # 사용자가 선택한 버튼 인덱스 (-1 = 아직 선택 안 함)
        self.callback = None  # 버튼 클릭 시 호출될 콜백 함수
        
        # 화면 중앙에 배치
        screen_width = 1280
        screen_height = 720
        self.rect = pygame.Rect(
            (screen_width - width) // 2,
            (screen_height - height) // 2,
            width,
            height
        )
        
        # 폰트 설정
        self.font = _resolve_font(font, 24) if font else pygame.font.SysFont("malgungothic", 24, bold=True)
        self.button_font = _resolve_font(font, 20) if font else pygame.font.SysFont("malgungothic", 20)
        
        # 버튼 배치
        self.button_rects = self._create_button_rects()
        
        # 색상 정의
        self.bg_color = (255, 245, 230)
        self.border_color = (150, 100, 50)
        self.text_color = (30, 30, 30)
        self.button_color = (200, 160, 80)
        self.button_hover_color = (220, 180, 100)
        self.button_border_color = (120, 90, 40)
    
    def _create_button_rects(self):
        # 버튼들을 창 하단에 균등 배치한다. (draw에서 동적 계산으로 오버라이드됨)
        button_height = 40
        button_spacing = 15
        total_button_width = sum(120 for _ in self.buttons) + button_spacing * (len(self.buttons) - 1)
        start_x = self.rect.centerx - total_button_width // 2
        button_y = self.rect.bottom - 60
        
        button_rects = []
        for idx, button_text in enumerate(self.buttons):
            x = start_x + idx * (120 + button_spacing)
            button_rect = pygame.Rect(x, button_y, 120, button_height)
            button_rects.append(button_rect)
        
        return button_rects
    
    def _calculate_button_rects(self, num_message_lines, line_height):
        # 메시지 줄 수를 기반으로 동적으로 버튼 rect를 계산한다.
        # 이 메소드는 draw()와 handle_event()에서 공통으로 사용된다.
        button_height = 40
        button_spacing = 15
        button_width = 120
        
        # 메시지 영역 높이 계산
        padding_top = 60  # 제목부터 메시지 시작까지
        padding_between = 20  # 메시지와 버튼 사이
        padding_bottom = 20  # 버튼 아래 여유
        
        message_total_height = num_message_lines * line_height
        total_needed_height = padding_top + message_total_height + padding_between + button_height + padding_bottom
        
        # 최소 높이 보장
        total_needed_height = max(200, total_needed_height)
        
        # 윈도우 높이 업데이트 및 중앙 정렬
        old_height = self.rect.height
        self.rect.height = total_needed_height
        self.rect.centery = 360  # 화면 중앙 (720 // 2)
        
        # 버튼 y 좌표 계산
        message_y = self.rect.top + padding_top
        button_y = message_y + message_total_height + padding_between
        
        # 버튼 배치
        total_button_width = sum(button_width for _ in self.buttons) + button_spacing * (len(self.buttons) - 1)
        start_x = self.rect.centerx - total_button_width // 2
        
        button_rects = []
        for idx, button_text in enumerate(self.buttons):
            x = start_x + idx * (button_width + button_spacing)
            button_rect = pygame.Rect(x, button_y, button_width, button_height)
            button_rects.append(button_rect)
        
        return button_rects
    
    def show(self, callback=None):
        # 알림창을 활성화한다.
        self.is_active = True
        self.selected_button = -1
        self.callback = callback
    
    def handle_event(self, event):
        # 마우스 클릭 이벤트를 처리한다.
        if not self.is_active:
            return
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # 각 버튼 클릭 확인
            for idx, button_rect in enumerate(self.button_rects):
                if button_rect.collidepoint(event.pos):
                    self.selected_button = idx
                    self.is_active = False
                    
                    # 콜백 함수 호출 (있으면)
                    if self.callback:
                        self.callback(idx)
                    return
    
    def draw(self, screen):
        # 알림창을 화면에 그린다.
        if not self.is_active:
            return
        
        # 반투명 배경 오버레이 (모달 효과)
        overlay = pygame.Surface((screen.get_width(), screen.get_height()), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        screen.blit(overlay, (0, 0))
        
        # 메시지 줄 바꿈 처리 및 높이 계산
        max_width = self.rect.width - 40
        lines = self._wrap_text(self.message, self.font, max_width)
        line_height = self.font.get_linesize()
        
        # 메시지 높이를 기반으로 동적으로 버튼 rect 계산
        self.button_rects = self._calculate_button_rects(len(lines), line_height)
        
        # 알림창 배경
        _draw_vintage_card(screen, self.rect, fill=VINTAGE_PALETTE["paper"], accent=VINTAGE_PALETTE["border"], radius=16)
        
        # 제목
        title_surface = self.font.render(self.title, True, VINTAGE_PALETTE["text"])
        title_rect = title_surface.get_rect(midtop=(self.rect.centerx, self.rect.top + 15))
        screen.blit(title_surface, title_rect)
        
        # 메시지 (줄 바꿈 처리)
        message_y = self.rect.top + 60
        for idx, line in enumerate(lines):
            line_surface = self.font.render(line, True, VINTAGE_PALETTE["text"])
            line_rect = line_surface.get_rect(midtop=(self.rect.centerx, message_y + idx * line_height))
            screen.blit(line_surface, line_rect)
        
        # 버튼 그리기
        mouse_pos = pygame.mouse.get_pos()
        for idx, button_rect in enumerate(self.button_rects):
            # 마우스 위에 있으면 hover 색상
            if button_rect.collidepoint(mouse_pos):
                fill_color = self.button_hover_color
            else:
                fill_color = self.button_color

            _draw_panel(screen, button_rect, fill_color, self.button_border_color, border_width=2, radius=10, shadow_offset=(3, 3), shadow_alpha=50)
            
            # 버튼 텍스트
            button_text = self.buttons[idx]
            text_surface = self.button_font.render(button_text, True, VINTAGE_PALETTE["text"])
            text_rect = text_surface.get_rect(center=button_rect.center)
            screen.blit(text_surface, text_rect)
    
    def _wrap_text(self, text, font, max_width):
        # 텍스트를 지정한 너비에 맞춰 줄 바꿈한다.
        lines = []
        for paragraph in text.split("\n"):
            if not paragraph:
                lines.append("")
                continue
            
            current_line = ""
            for character in paragraph:
                test_line = current_line + character
                if font.size(test_line)[0] <= max_width:
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line)
                    current_line = character
            
            if current_line:
                lines.append(current_line)
        
        return lines
    
    def get_selected_button(self):
        # 선택된 버튼의 인덱스를 반환한다. (-1이면 아직 선택 안 함)
        return self.selected_button


class MuseumRoom:
    def __init__(self, room_id, x, y, width=360, height=240):
        # 박물관의 각 방 정보와 슬롯 위치를 저장한다.
        self.room_id = room_id
        self.rect = pygame.Rect(x, y, width, height)
        self.artifact = None
        self.slot_size = (120, 90)
        
        # 방 내부 커스터마이징 요소들
        self.wallpaper = None  # 벽지 (색상)
        self.ceiling = None    # 천장 (색상)
        self.floor = None      # 바닥 (색상)
        self.decorations = []  # 장식 (텍스트 리스트)

    def get_slot_rect(self, camera_x):
        # 카메라 위치를 반영한 슬롯의 화면 좌표를 계산한다.
        slot_width, slot_height = self.slot_size
        screen_x = self.rect.x - camera_x + (self.rect.width - slot_width) // 2
        screen_y = self.rect.y + 70
        return pygame.Rect(screen_x, screen_y, slot_width, slot_height)

    def get_screen_rect(self, camera_x):
        # 카메라 위치를 반영한 방 전체의 화면 좌표를 반환한다.
        return self.rect.move(-camera_x, 0)

    def get_decoration_rect(self, deco_index, camera_x, parent):
        # 특정 장식의 화면 사각형을 계산해서 반환한다.
        if deco_index < 0 or deco_index >= len(self.decorations):
            return None
        decoration = self.decorations[deco_index]
        screen_rect = self.get_screen_rect(camera_x)
        deco_size = min(48, int(self.rect.width * 0.12))

        # 상대 좌표 값 사용 (0..1), 없으면 기본 배치
        if isinstance(decoration, dict):
            x_rel = float(decoration.get("x", 0.1 + deco_index * 0.2))
            y_rel = float(decoration.get("y", 0.1))
        else:
            x_rel = 0.1 + deco_index * 0.2
            y_rel = 0.1

        interior_x = screen_rect.left + 10
        interior_w = max(10, screen_rect.width - 20 - deco_size)
        interior_y = screen_rect.top + 10
        # 바닥 영역(약 20픽셀)을 제외한 높이 계산 (투명벽)
        interior_h = max(10, screen_rect.height - 20 - deco_size)

        deco_x = int(interior_x + max(0.0, min(1.0, x_rel)) * interior_w)
        deco_y = int(interior_y + max(0.0, min(1.0, y_rel)) * interior_h)

        return pygame.Rect(deco_x, deco_y, deco_size, deco_size)

    def can_install_artifact(self):
        # 슬롯에 유물을 설치할 수 있는지 확인한다.
        return self.artifact is None

    def install_artifact(self, artifact_name):
        # 비어 있을 때만 유물을 설치한다.
        if self.artifact is None:
            self.artifact = artifact_name
            return True
        return False

    def draw(self, screen, camera_x, parent):
        # 카메라 이동을 반영한 실제 화면 위치를 계산한다.
        screen_rect = self.rect.move(-camera_x, 0)
        # 화면에 보이지 않으면 그리지 않음
        if screen_rect.right < 0 or screen_rect.left > screen.get_width():
            return

        # parent는 보통 MuseumSetup 인스턴스로 전달되며, 폰트와 이미지 로더를 제공한다.
        font = getattr(parent, "font", pygame.font.Font(None, 20))

        # 방의 기본 색상과 외곽선 스타일을 정한다.
        roof_rect = pygame.Rect(screen_rect.x, screen_rect.y - 26, screen_rect.width, 28)
        body_color = (226, 214, 186)
        roof_color = (172, 144, 104)
        border_color = (84, 68, 42)
        slot_color = (245, 238, 220)
        wall_thickness = 4
        door_gap_width = 15
        door_gap_height = 116
        door_top = screen_rect.bottom - door_gap_height - 8

        # 방 내부 색상 결정 (벽지가 설정되면 그 색상 사용)
        interior_color = self.wallpaper if self.wallpaper else body_color
        
        # 천장 렌더링
        ceiling_color = self.ceiling if self.ceiling else roof_color
        pygame.draw.rect(screen, ceiling_color, roof_rect, border_radius=6)
        pygame.draw.rect(screen, border_color, roof_rect, wall_thickness, border_radius=6)
        
        # 방 내부는 벽 두께를 제외한 영역만 채운다 (투명 오버레이 제거)
        inner_rect = pygame.Rect(screen_rect.left + wall_thickness, screen_rect.top + wall_thickness, max(0, screen_rect.width - wall_thickness*2), max(0, screen_rect.height - wall_thickness*2))
        pygame.draw.rect(screen, interior_color, inner_rect)
        
        # 바닥 렌더링 (바닥이 설정되면 그 색상으로 렌더링)
        floor_y = screen_rect.bottom - 20
        if self.floor:
            pygame.draw.rect(screen, self.floor, (screen_rect.left + 4, floor_y + 10, screen_rect.width - 5, 10))
        else:
            pygame.draw.rect(screen, (135, 110, 68), (screen_rect.left + 4, floor_y + 10, screen_rect.width - 5, 10))

        left_open_y = door_top
        left_open_h = door_gap_height
        left_wall_top = pygame.Rect(screen_rect.left, screen_rect.top, wall_thickness, left_open_y - screen_rect.top)
        left_wall_bottom = pygame.Rect(screen_rect.left, left_open_y + left_open_h, wall_thickness, screen_rect.bottom - (left_open_y + left_open_h))
        right_wall_top = pygame.Rect(screen_rect.right - wall_thickness, screen_rect.top, wall_thickness, left_open_y - screen_rect.top)
        right_wall_bottom = pygame.Rect(screen_rect.right - wall_thickness, left_open_y + left_open_h, wall_thickness, screen_rect.bottom - (left_open_y + left_open_h))

        # 좌우 가운데는 문처럼 비우고, 위아래만 벽으로 남긴다.
        for wall_part in (left_wall_top, left_wall_bottom, right_wall_top, right_wall_bottom):
            pygame.draw.rect(screen, border_color, wall_part)

        # 좌우 출입구를 문틀처럼 보이게 그린다.
        left_door = pygame.Rect(screen_rect.left, left_open_y, door_gap_width, left_open_h)
        right_door = pygame.Rect(screen_rect.right - door_gap_width, left_open_y, door_gap_width, left_open_h)
        pygame.draw.rect(screen, (205, 190, 154), left_door, border_radius=6)
        pygame.draw.rect(screen, (205, 190, 154), right_door, border_radius=6)
        pygame.draw.rect(screen, border_color, left_door, 2, border_radius=6)
        pygame.draw.rect(screen, border_color, right_door, 2, border_radius=6)

        left_door_opening = pygame.Rect(screen_rect.left + wall_thickness, left_open_y + 8, door_gap_width - wall_thickness, left_open_h - 16)
        right_door_opening = pygame.Rect(screen_rect.right - door_gap_width, left_open_y + 8, door_gap_width - wall_thickness, left_open_h - 16)
        #pygame.draw.rect(screen, (241, 235, 222), left_door_opening, border_radius=4)
        #pygame.draw.rect(screen, (241, 235, 222), right_door_opening, border_radius=4)

        door_frame_color = (118, 93, 60)
        #pygame.draw.rect(screen, door_frame_color, left_door_opening, 2, border_radius=4)
        #pygame.draw.rect(screen, door_frame_color, right_door_opening, 2, border_radius=4)

        # 방 중앙의 전시 슬롯을 표시한다.
        slot_rect = self.get_slot_rect(camera_x)
        pygame.draw.rect(screen, slot_color, slot_rect, border_radius=10)
        pygame.draw.rect(screen, border_color, slot_rect, 2, border_radius=10)
        
        # 장식 렌더링 (이미지 스티커 또는 색상 박스, 위치/회전/스케일 지원)
        if self.decorations:
            for idx, decoration in enumerate(self.decorations[:3]):  # 최대 3개 표시
                # use the camera_x parameter passed to draw() so decorations follow camera
                deco_rect = self.get_decoration_rect(idx, camera_x, parent)
                if not deco_rect:
                    continue

                base_size = deco_rect.width
                scale = float(decoration.get("scale", 1.0)) if isinstance(decoration, dict) else 1.0
                draw_size = max(6, int(base_size * scale))
                center = deco_rect.center

                if isinstance(decoration, dict):
                    img_path = decoration.get("image_path", "")
                    img = None
                    if img_path:
                        loader = getattr(parent, "load_artifact_image", None)
                        if callable(loader):
                            img = loader(img_path)

                    if img:
                        # 크기 조절 및 회전
                        try:
                            scaled_img = pygame.transform.smoothscale(img, (draw_size, draw_size))
                            rotation = float(decoration.get("rotation", 0))
                            if rotation:
                                rotated = pygame.transform.rotate(scaled_img, rotation)
                                rrect = rotated.get_rect(center=center)
                                screen.blit(rotated, rrect.topleft)
                            else:
                                rrect = scaled_img.get_rect(center=center)
                                screen.blit(scaled_img, rrect.topleft)
                        except Exception:
                            pygame.draw.rect(screen, (200, 180, 150), pygame.Rect(center[0]-draw_size//2, center[1]-draw_size//2, draw_size, draw_size))
                    else:
                        color = getattr(parent, "_parse_rgb_color", lambda v, d: d)(decoration.get("color", ""), (200, 180, 150))
                        rect = pygame.Rect(center[0]-draw_size//2, center[1]-draw_size//2, draw_size, draw_size)
                        pygame.draw.rect(screen, color, rect, border_radius=6)
                        pygame.draw.rect(screen, (100, 80, 50), rect, 2, border_radius=6)
                        name = decoration.get("name", "")
                        if name:
                            txt = pygame.font.Font(None, 14).render(name, True, (60, 50, 30))
                            screen.blit(txt, (rect.x + 4, rect.y + 4))
                else:
                    # 문자열인 예전 방식: 간단한 텍스트로 표시
                    small_text = pygame.font.Font(None, 14).render(str(decoration), True, (80, 60, 40))
                    small_rect = small_text.get_rect(center=deco_rect.center)
                    screen.blit(small_text, small_rect)

                # 선택된 장식이면 라디얼 버튼 표시 및 상호작용 영역 추가
                sel = getattr(parent, "selected_decoration", None)
                if sel and sel[0] is self and sel[1] == idx:
                    control_surface = getattr(parent, "decoration_ui_surface", screen)
                    # 버튼 배치: 위(이동), 오른쪽(회전), 아래(크기), 왼쪽(삭제)
                    cx, cy = center
                    bsize = 30
                    offset = max(draw_size//2 + 12, 36)
                    rotation_mode = getattr(parent, "rotation_mode", None)
                    is_rotation_target = rotation_mode and rotation_mode[0] is self and rotation_mode[1] == idx

                    if is_rotation_target:
                        # 회전 모드: 원형 궤도 + X 버튼만 표시한다.
                        rotation = float(decoration.get("rotation", 0)) if isinstance(decoration, dict) else 0.0
                        rotate_radius = max(draw_size // 2 + 28, 46)
                        rotate_handle = _polar_point((cx, cy), rotation, rotate_radius)
                        pygame.draw.circle(control_surface, (140, 110, 60), (cx, cy), rotate_radius, 2)
                        pygame.draw.line(control_surface, (140, 110, 60), (cx, cy), rotate_handle, 2)
                        pygame.draw.circle(control_surface, (240, 220, 180), rotate_handle, 12)
                        pygame.draw.circle(control_surface, (140, 110, 60), rotate_handle, 12, 2)
                        rotate_rect = pygame.Rect(rotate_handle[0] - 12, rotate_handle[1] - 12, 24, 24)
                        btn = {"rect": rotate_rect, "action": "rotate", "room": self, "deco_index": idx, "ignore_collision": True}
                        parent.interaction_buttons.append(btn)

                        close_rect = pygame.Rect(cx + rotate_radius + 10, cy - 14, 28, 28)
                        pygame.draw.circle(control_surface, (240, 220, 180), close_rect.center, 14)
                        pygame.draw.circle(control_surface, (140, 110, 60), close_rect.center, 14, 2)
                        x_label = pygame.font.Font(None, 24).render("X", True, (80, 60, 40))
                        control_surface.blit(x_label, x_label.get_rect(center=close_rect.center))
                        parent.interaction_buttons.append({"rect": close_rect, "action": "close_rotate", "room": self, "deco_index": idx, "ignore_collision": True})
                    elif getattr(parent, "size_mode", None) and parent.size_mode[0] is self and parent.size_mode[1] == idx:
                        # 크기 모드: 커짐/작아짐 버튼 + X 버튼만 표시한다.
                        scale = float(decoration.get("scale", 1.0)) if isinstance(decoration, dict) else 1.0
                        size_radius = max(draw_size // 2 + 34, 50)
                        plus_pos = _polar_point((cx, cy), 90, size_radius)
                        minus_pos = _polar_point((cx, cy), 270, size_radius)
                        pygame.draw.circle(control_surface, (140, 110, 60), (cx, cy), size_radius, 2)

                        plus_rect = pygame.Rect(plus_pos[0] - 14, plus_pos[1] - 14, 28, 28)
                        minus_rect = pygame.Rect(minus_pos[0] - 14, minus_pos[1] - 14, 28, 28)

                        can_grow = scale < 2.0
                        can_shrink = scale > 0.6

                        if can_grow:
                            pygame.draw.circle(control_surface, (240, 220, 180), plus_rect.center, 14)
                            pygame.draw.circle(control_surface, (140, 110, 60), plus_rect.center, 14, 2)
                            plus_label = pygame.font.Font(None, 26).render("+", True, (80, 60, 40))
                            control_surface.blit(plus_label, plus_label.get_rect(center=plus_rect.center))
                            parent.interaction_buttons.append({"rect": plus_rect, "action": "size_up", "room": self, "deco_index": idx, "ignore_collision": True})

                        if can_shrink:
                            pygame.draw.circle(control_surface, (240, 220, 180), minus_rect.center, 14)
                            pygame.draw.circle(control_surface, (140, 110, 60), minus_rect.center, 14, 2)
                            minus_label = pygame.font.Font(None, 26).render("-", True, (80, 60, 40))
                            control_surface.blit(minus_label, minus_label.get_rect(center=minus_rect.center))
                            parent.interaction_buttons.append({"rect": minus_rect, "action": "size_down", "room": self, "deco_index": idx, "ignore_collision": True})

                        close_rect = pygame.Rect(cx + size_radius + 10, cy - 14, 28, 28)
                        pygame.draw.circle(control_surface, (240, 220, 180), close_rect.center, 14)
                        pygame.draw.circle(control_surface, (140, 110, 60), close_rect.center, 14, 2)
                        x_label = pygame.font.Font(None, 24).render("X", True, (80, 60, 40))
                        control_surface.blit(x_label, x_label.get_rect(center=close_rect.center))
                        parent.interaction_buttons.append({"rect": close_rect, "action": "close_size", "room": self, "deco_index": idx, "ignore_collision": True})
                    else:
                        buttons = [
                            ("position", (cx, cy - offset)),
                            ("rotate", (cx + offset, cy)),
                            ("size", (cx, cy + offset)),
                            ("delete", (cx - offset, cy)),
                        ]

                        for action, (bx, by) in buttons:
                            # 버튼은 벽/바닥 충돌에 맞춰 재배치하지 않고 항상 십자가 형태를 유지한다.
                            cbx = int(bx)
                            cby = int(by)
                            brect = pygame.Rect(int(cbx - bsize/2), int(cby - bsize/2), bsize, bsize)
                            pygame.draw.circle(control_surface, (240, 220, 180), (cbx, cby), bsize//2)
                            pygame.draw.circle(control_surface, (140, 110, 60), (cbx, cby), bsize//2, 2)
                            # draw icon instead of text
                            _draw_icon(control_surface, action, (cbx, cby), bsize-8)
                            # register
                            btn = {"rect": brect, "action": action, "room": self, "deco_index": idx, "ignore_collision": True}
                            print(f"[DEBUG] Register button '{action}' for room {self.room_id} deco {idx} at {brect}")
                            parent.interaction_buttons.append(btn)

                        close_center = (cx + offset, cy - offset)
                        close_rect = pygame.Rect(int(close_center[0] - bsize/2), int(close_center[1] - bsize/2), bsize, bsize)
                        pygame.draw.circle(control_surface, (240, 220, 180), (int(close_center[0]), int(close_center[1])), bsize//2)
                        pygame.draw.circle(control_surface, (140, 110, 60), (int(close_center[0]), int(close_center[1])), bsize//2, 2)
                        x_label = pygame.font.Font(None, 24).render("X", True, (80, 60, 40))
                        control_surface.blit(x_label, x_label.get_rect(center=close_rect.center))
                        parent.interaction_buttons.append({"rect": close_rect, "action": "close_selection", "room": self, "deco_index": idx, "ignore_collision": True})

        # 방 번호와 유물 상태를 그린다.
        label = font.render(f"방 {self.room_id}", True, border_color)
        label_rect = label.get_rect(midtop=(screen_rect.centerx, screen_rect.y + 10))
        screen.blit(label, label_rect)

        if self.artifact:
            artifact_text = font.render(self.artifact, True, (60, 45, 26))
            artifact_rect = artifact_text.get_rect(center=slot_rect.center)
            screen.blit(artifact_text, artifact_rect)
        else:
            empty_text = font.render("빈 슬롯", True, (120, 108, 86))
            empty_rect = empty_text.get_rect(center=slot_rect.center)
            screen.blit(empty_text, empty_rect)


class MuseumSetup:
    def __init__(self, screen_width, screen_height, font, small_font, starting_money=2000, room_cost=1000):
        # 횡스크롤 박물관 설계 모드 전체 상태를 관리한다.
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.money = starting_money
        self.room_cost = room_cost
        self.camera_x = 0
        self.camera_speed = 12
        
        # 박물관 명성 시스템
        self.reputation = 1  # 초기 명성 1 (레벨)
        self.cumulative_wealth = 0  # 누적 수익 추적
        self.cumulative_artifacts = 0  # 누적 보유 유물 수
        self.room_width = 360
        self.room_height = 240
        self.room_gap = 0
        # UI 레이아웃: 상단에서 박물관 렌더링, 하단에 탭/팔레트 표시
        self.palette_height = 180
        self.museum_height = screen_height - self.palette_height
        # 방들이 탭 메뉴 위에 완전히 보이도록 base_y를 조정한다.
        self.base_y = self.museum_height - self.room_height - 30
        # HUD와 방 이름에 사용할 폰트 정보를 보관한다.
        # 생성자는 폰트 경로(문자열) 또는 이미 생성된 pygame.font.Font 객체를 받을 수 있다.
        self.font_source = font
        self.small_font_source = small_font
        # 실제 Font 객체는 안전한 헬퍼로 생성한다.
        self.font = _resolve_font(self.font_source, 20)
        self.small_font = _resolve_font(self.small_font_source, 18)
        
        # 유물 인벤토리 시스템
        self.artifact_names = ["화석", "그림", "유물", "도자기"]
        self.artifact_inventory_path = os.path.join("assets", "data", "artifactInventory.csv")
        self.artifact_image_cache = {}
        self.lock_image = None  # 락 이미지 캐시
        self.artifact_inventory = self.load_artifact_inventory()
        self._load_lock_image()
        self.artifact_catalog_path = os.path.join("assets", "data", "artifacts.csv")
        self.artifact_catalog = self.load_artifact_catalog()
        loaded_artifact_names = [item.get("name", "") for item in self.artifact_catalog if item.get("name")]
        if loaded_artifact_names:
            self.artifact_names = loaded_artifact_names
            self.artifact_inventory = self.load_artifact_inventory()
        self.customization_catalog_paths = {
            1: os.path.join("assets", "data", "wallpaper.csv"),
            2: os.path.join("assets", "data", "ceiling.csv"),
            3: os.path.join("assets", "data", "floor.csv"),
            4: os.path.join("assets", "data", "decoration.csv"),
        }
        
        # 시작 시 첫 번째 방 하나만 생성한다.
        # 화면 가운데에 첫 방이 오도록 x 좌표를 계산해서 배치한다.
        center_x = (self.screen_width - self.room_width) // 2
        self.rooms = [MuseumRoom(1, center_x, self.base_y, self.room_width, self.room_height)]
        
        # 드래그 시스템 (드래그로만 설치/제거)
        self.dragging_artifact = None  # (source, artifact_name)
        # source: "palette" | "room"
        
        # 탭 메뉴 설정 (유물, 벽지, 천장, 바닥, 장식)
        self.tabs = ["유물", "벽지", "천장", "바닥", "장식"]
        self.selected_tab = 0
        self.tab_width = 80
        self.tab_height = 30
        
        # 각 탭별 아이템 목록 (유물은 인벤토리 기반, 나머지는 CSV 기반)
        self.tab_items = {0: []}  # 유물 - 아래에서 동적 생성
        self.tab_items[1] = self.load_customization_catalog(
            self.customization_catalog_paths[1],
            self.default_customization_catalog(1),
        )
        self.tab_items[2] = self.load_customization_catalog(
            self.customization_catalog_paths[2],
            self.default_customization_catalog(2),
        )
        self.tab_items[3] = self.load_customization_catalog(
            self.customization_catalog_paths[3],
            self.default_customization_catalog(3),
        )
        self.tab_items[4] = self.load_customization_catalog(
            self.customization_catalog_paths[4],
            self.default_customization_catalog(4),
        )
        self._normalize_decoration_image_paths()
        # 유물 팔레트를 인벤토리 기반으로 초기화
        self._update_artifact_palette()
        self.decoration_appeal = 0.0
        self._recalculate_permanent_appeal()
        
        # 현재 선택된 팔레트 아이템 (탭별로 추적)
        self.selected_palette_item = {tab_idx: 0 for tab_idx in range(len(self.tabs))}
        
        # 드래그 상태 추적
        self.is_dragging = False
        self.drag_start_pos = None
        self.drag_item = None  # (tab_index, item_data)
        
        # 알림창 시스템
        self.message_box = MessageBox("아이템 구매", "")
        self.pending_purchase = None  # 구매 대기 중의 아이템 (tab_idx, item_data, item_list)
        # 장식 선택/편집 상태
        self.selected_decoration = None  # (room, deco_index)
        self.interaction_buttons = []  # list of dicts: {rect, action, room, deco_index}
        self.dragging_decoration = None  # (room, deco_index)
        # interaction drag state for radial controls: (action, room, idx, start_mouse_x, start_value)
        self.interaction_drag = None
        # 회전 전용 UI 상태: (room, deco_index) 또는 None
        self.rotation_mode = None
        # 크기 전용 UI 상태: (room, deco_index) 또는 None
        self.size_mode = None
        # 다음 날로 가기 버튼
        self.next_day_button_rect = None
        self.next_day_button_clicked = False

    def _decoration_image_defaults(self):
        return {
            "액자": "assets/image/decoration/frame.png",
            "조각상": "assets/image/decoration/statue.png",
            "식물": "assets/image/decoration/plant.png",
            "시계": "assets/image/decoration/clock.png",
        }

    def _normalize_decoration_image_paths(self):
        defaults = self._decoration_image_defaults()

        for item in self.tab_items.get(4, []):
            if isinstance(item, dict):
                name = item.get("name", "")
                if name in defaults and not item.get("image_path"):
                    item["image_path"] = defaults[name]

        for room in self.rooms:
            for decoration in getattr(room, "decorations", []):
                if isinstance(decoration, dict):
                    name = decoration.get("name", "")
                    if name in defaults and not decoration.get("image_path"):
                        decoration["image_path"] = defaults[name]

    def _serialize_color(self, color):
        if color is None:
            return None
        return [int(channel) for channel in color]

    def export_state(self):
        room_states = []
        for room in self.rooms:
            room_states.append(
                {
                    "room_id": int(room.room_id),
                    "artifact": room.artifact,
                    "wallpaper": self._serialize_color(room.wallpaper),
                    "ceiling": self._serialize_color(room.ceiling),
                    "floor": self._serialize_color(room.floor),
                    "decorations": list(room.decorations),
                }
            )

        return {
            "money": int(self.money),
            "room_cost": int(self.room_cost),
            "reputation": int(self.reputation),
            "cumulative_wealth": int(self.cumulative_wealth),
            "cumulative_artifacts": int(self.cumulative_artifacts),
            "artifact_inventory": self.artifact_inventory,
            "artifact_names": list(self.artifact_names),
            "tab_items": self.tab_items,
            "rooms": room_states,
        }

    def import_state(self, state):
        state = state or {}
        self.money = int(state.get("money", self.money))
        self.room_cost = int(state.get("room_cost", self.room_cost))
        self.reputation = int(state.get("reputation", self.reputation))
        self.cumulative_wealth = int(state.get("cumulative_wealth", self.cumulative_wealth))
        self.cumulative_artifacts = int(state.get("cumulative_artifacts", self.cumulative_artifacts))

        saved_names = state.get("artifact_names")
        if isinstance(saved_names, list) and saved_names:
            self.artifact_names = list(saved_names)

        saved_inventory = state.get("artifact_inventory")
        if isinstance(saved_inventory, dict):
            self.artifact_inventory = saved_inventory
        self.save_artifact_inventory()

        saved_tab_items = state.get("tab_items")
        if isinstance(saved_tab_items, dict):
            normalized = {}
            for key, value in saved_tab_items.items():
                try:
                    normalized[int(key)] = value
                except (TypeError, ValueError):
                    continue
            if normalized:
                self.tab_items.update(normalized)
                for tab_idx, csv_path in self.customization_catalog_paths.items():
                    items = self.tab_items.get(tab_idx)
                    if isinstance(items, list):
                        self.save_customization_catalog(csv_path, items)

        saved_rooms = state.get("rooms")
        if isinstance(saved_rooms, list) and saved_rooms:
            self.rooms = []
            for idx, room_state in enumerate(saved_rooms, start=1):
                room_x = ((idx - 1) * self.room_width) + ((self.screen_width - self.room_width) // 2)
                room = MuseumRoom(
                    int(room_state.get("room_id", idx)),
                    room_x,
                    self.base_y,
                    self.room_width,
                    self.room_height,
                )
                room.artifact = room_state.get("artifact")
                wallpaper = room_state.get("wallpaper")
                ceiling = room_state.get("ceiling")
                floor = room_state.get("floor")
                room.wallpaper = tuple(wallpaper) if isinstance(wallpaper, list) and len(wallpaper) == 3 else self._parse_rgb_color(wallpaper, None)
                room.ceiling = tuple(ceiling) if isinstance(ceiling, list) and len(ceiling) == 3 else self._parse_rgb_color(ceiling, None)
                room.floor = tuple(floor) if isinstance(floor, list) and len(floor) == 3 else self._parse_rgb_color(floor, None)
                room.decorations = list(room_state.get("decorations", []))
                self.rooms.append(room)

        self._normalize_decoration_image_paths()
        self._update_artifact_palette()
        self._recalculate_permanent_appeal()

    def set_font(self, font, size):
        # 설계 모드 전체에서 사용할 폰트 크기를 바꾼다.
        self.font_source = font
        self.small_font_source = font
        self.font = _resolve_font(self.font_source, size)
        self.small_font = _resolve_font(self.small_font_source, max(18, size - 4))

    def _update_artifact_palette(self):
        # 현재 인벤토리 상태에 따라 유물 팔레트(탭 0)를 업데이트한다.
        # 인벤토리가 1 이상인 유물만 표시한다.
        self.tab_items[0] = [name for name in self.artifact_names if self.artifact_inventory.get(name, {}).get("count", 0) > 0]

    def _decoration_bonus_for_item(self, item):
        if not isinstance(item, dict):
            return 0.0
        price = max(0, int(item.get("price", 0) or 0))
        bonus = 0.08 + min(0.22, price / 900.0)
        name = str(item.get("name", ""))
        if "조각" in name or "시계" in name:
            bonus += 0.03
        return round(bonus, 3)

    def _recalculate_permanent_appeal(self):
        decoration_items = self.tab_items.get(4, [])
        total_bonus = 0.0
        for item in decoration_items:
            if isinstance(item, dict) and int(item.get("unlock", 0) or 0) == 0:
                total_bonus += self._decoration_bonus_for_item(item)
        self.decoration_appeal = round(total_bonus, 3)

    def _process_purchase(self):
        # 아이템 구매를 처리한다.
        if not self.pending_purchase:
            return
        
        tab_idx, item, item_list = self.pending_purchase
        item_price = int(item.get("price", 0)) if isinstance(item, dict) else 0
        
        # 돈이 충분한지 확인
        if self.money < item_price:
            # 돈 부족 알림 (나중에 구현 가능)
            return
        
        # 구매 처리
        self.money -= item_price
        item["unlock"] = 0  # unlock 상태를 0으로 변경 (언락됨)
        
        # CSV 저장
        if tab_idx != 0:
            # 커스터마이징 아이템 CSV 저장
            csv_path = self.customization_catalog_paths.get(tab_idx)
            if csv_path:
                self.save_customization_catalog(csv_path, item_list)

    def _process_purchase(self):
        if not self.pending_purchase:
            return

        tab_idx, item, item_list = self.pending_purchase
        item_price = int(item.get("price", 0)) if isinstance(item, dict) else 0
        if self.money < item_price:
            return

        self.money -= item_price
        if isinstance(item, dict):
            item["unlock"] = 0
        if tab_idx == 4:
            self._recalculate_permanent_appeal()

        if tab_idx != 0:
            csv_path = self.customization_catalog_paths.get(tab_idx)
            if csv_path:
                self.save_customization_catalog(csv_path, item_list)

    def _parse_rgb_color(self, value, default=None):
        # CSV에서 읽은 RGB 문자열을 pygame 색상 튜플로 바꾼다.
        if default is None:
            default = (220, 220, 220)
        if isinstance(value, tuple) and len(value) == 3:
            return value
        if not value:
            return default

        try:
            parts = [int(part.strip()) for part in str(value).split(",")]
            if len(parts) != 3:
                return default
            return tuple(max(0, min(255, part)) for part in parts)
        except ValueError:
            return default

    def default_customization_catalog(self, tab_idx):
        # 벽지/천장/바닥/장식의 기본 CSV 데이터를 반환한다.
        if tab_idx == 1:
            return [
                {"id": 1, "name": "크림 벽지", "unlock": 0, "price": 100, "image_path": "", "color": "255,230,200"},
                {"id": 2, "name": "하늘 벽지", "unlock": 0, "price": 120, "image_path": "", "color": "200,220,255"},
                {"id": 3, "name": "장미 벽지", "unlock": 0, "price": 140, "image_path": "", "color": "255,190,190"},
                {"id": 4, "name": "숲 벽지", "unlock": 0, "price": 160, "image_path": "", "color": "190,230,190"},
            ]
        if tab_idx == 2:
            return [
                {"id": 1, "name": "밝은 천장", "unlock": 0, "price": 90, "image_path": "", "color": "235,235,235"},
                {"id": 2, "name": "회색 천장", "unlock": 0, "price": 110, "image_path": "", "color": "200,200,200"},
                {"id": 3, "name": "나무 천장", "unlock": 0, "price": 130, "image_path": "", "color": "180,150,110"},
            ]
        if tab_idx == 3:
            return [
                {"id": 1, "name": "나무 바닥", "unlock": 0, "price": 100, "image_path": "", "color": "190,160,110"},
                {"id": 2, "name": "밝은 바닥", "unlock": 0, "price": 120, "image_path": "", "color": "210,190,160"},
                {"id": 3, "name": "짙은 바닥", "unlock": 0, "price": 140, "image_path": "", "color": "160,120,90"},
            ]
        if tab_idx == 4:
            return [
                {"id": 1, "name": "액자", "unlock": 0, "price": 80, "image_path": "assets/image/decoration/frame.png", "color": "210,190,150"},
                {"id": 2, "name": "조각상", "unlock": 0, "price": 120, "image_path": "assets/image/decoration/statue.png", "color": "180,180,190"},
                {"id": 3, "name": "식물", "unlock": 0, "price": 100, "image_path": "assets/image/decoration/plant.png", "color": "140,200,140"},
                {"id": 4, "name": "시계", "unlock": 0, "price": 150, "image_path": "assets/image/decoration/clock.png", "color": "200,170,120"},
            ]
        return []

    def save_customization_catalog(self, csv_path, items):
        # 탭별 커스터마이징 목록을 CSV로 저장한다.
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["id", "name", "unlock", "price", "image_path", "color"])
            for item in items:
                writer.writerow([
                    item.get("id", ""),
                    item.get("name", ""),
                    int(item.get("unlock", 0)),
                    int(item.get("price", 0)),
                    item.get("image_path", ""),
                    item.get("color", ""),
                ])

    def load_customization_catalog(self, csv_path, default_items):
        # CSV에서 탭별 커스터마이징 목록을 읽고, 없으면 기본값을 만든다.
        items = []
        if os.path.exists(csv_path):
            try:
                with open(csv_path, "r", encoding="utf-8-sig", newline="") as file:
                    reader = csv.DictReader(file)
                    for row in reader:
                        items.append({
                            "id": row.get("id", "").strip(),
                            "name": row.get("name", "").strip(),
                            "unlock": int(row.get("unlock", 0) or 0),
                            "price": int(row.get("price", 0) or 0),
                            "image_path": row.get("image_path", "").strip(),
                            "color": row.get("color", "").strip(),
                        })
            except Exception:
                items = list(default_items)
        else:
            items = list(default_items)
            self.save_customization_catalog(csv_path, items)

        if not items:
            items = list(default_items)
        return items

    def load_artifact_catalog(self):
        csv_path = getattr(self, "artifact_catalog_path", os.path.join("assets", "data", "artifacts.csv"))
        if not os.path.exists(csv_path):
            return []

        for encoding in ("utf-8-sig", "utf-8", "cp949"):
            try:
                with open(csv_path, "r", encoding=encoding, newline="") as file:
                    reader = csv.DictReader(file)
                    parsed = []
                    for row in reader:
                        name = row.get("name", "").strip()
                        if not name:
                            continue
                        parsed.append({
                            "name": name,
                            "grade": (row.get("grade", "C") or "C").strip(),
                            "image_path": row.get("image_path", "").strip(),
                        })
                    if parsed:
                        return parsed
            except UnicodeDecodeError:
                continue
            except Exception:
                return []
        return []

    def default_artifact_inventory(self):
        # 기본 유물 인벤토리 수량을 반환한다.
        default_images = {
            "화석": os.path.join("assets", "image", "artifact_fossil.png"),
            "그림": os.path.join("assets", "image", "artifact_picture.png"),
            "유물": os.path.join("assets", "image", "artifact_relic.png"),
            "도자기": os.path.join("assets", "image", "artifact_pottery.png"),
        }
        return {
            name: {
                "count": 1,
                "image_path": default_images.get(name, "")
            }
            for name in self.artifact_names
        }

    def default_artifact_inventory(self):
        default_images = {
            item.get("name", ""): item.get("image_path", "")
            for item in getattr(self, "artifact_catalog", [])
            if item.get("name")
        }
        starter_artifact = None
        for item in getattr(self, "artifact_catalog", []):
            if (item.get("grade", "") or "").strip().upper() == "C" and item.get("name"):
                starter_artifact = item.get("name")
                break

        if starter_artifact is None and self.artifact_names:
            starter_artifact = self.artifact_names[0]

        return {
            name: {
                "count": 1 if name == starter_artifact else 0,
                "image_path": default_images.get(name, "")
            }
            for name in self.artifact_names
        }

    def _load_lock_image(self):
        # lock.png를 미리 로드해서 캐시한다.
        lock_path = os.path.join("assets", "image", "etc", "lock.png")
        if os.path.exists(lock_path):
            try:
                self.lock_image = pygame.image.load(lock_path).convert_alpha()
            except Exception:
                self.lock_image = None

    def load_artifact_image(self, image_path):
        # 이미지가 있으면 캐시해서 불러오고, 없으면 None을 반환한다.
        if not image_path:
            return None
        if image_path in self.artifact_image_cache:
            return self.artifact_image_cache[image_path]
        if not os.path.exists(image_path):
            self.artifact_image_cache[image_path] = None
            return None
        try:
            image = pygame.image.load(image_path).convert_alpha()
            self.artifact_image_cache[image_path] = image
            return image
        except Exception:
            self.artifact_image_cache[image_path] = None
            return None

    def load_artifact_inventory(self):
        # CSV에서 유물 인벤토리를 읽어오고, 없으면 기본값을 만든다.
        inventory = self.default_artifact_inventory()

        if os.path.exists(self.artifact_inventory_path):
            try:
                with open(self.artifact_inventory_path, "r", encoding="utf-8-sig", newline="") as file:
                    reader = csv.DictReader(file)
                    for row in reader:
                        name = row.get("name", "").strip()
                        if name in inventory:
                            try:
                                inventory[name]["count"] = max(0, int(row.get("count", 0)))
                            except ValueError:
                                inventory[name]["count"] = 0
                            image_path = row.get("image_path", "").strip()
                            if image_path:
                                inventory[name]["image_path"] = image_path
            except Exception:
                inventory = self.default_artifact_inventory()
        else:
            self.save_artifact_inventory(inventory)

        return inventory

    def save_artifact_inventory(self, inventory=None):
        # 현재 유물 인벤토리를 CSV로 저장한다.
        if inventory is None:
            inventory = self.artifact_inventory

        os.makedirs(os.path.dirname(self.artifact_inventory_path), exist_ok=True)
        with open(self.artifact_inventory_path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["name", "count", "image_path"])
            for name in self.artifact_names:
                artifact_data = inventory.get(name, {})
                if isinstance(artifact_data, dict):
                    count = int(artifact_data.get("count", 0))
                    image_path = artifact_data.get("image_path", "")
                else:
                    count = int(artifact_data)
                    image_path = ""
                writer.writerow([name, count, image_path])

    def add_artifact_to_inventory(self, artifact_name, amount=1):
        # 유물을 인벤토리에 다시 넣고 CSV도 갱신한다.
        if artifact_name not in self.artifact_inventory:
            return
        self.artifact_inventory[artifact_name]["count"] += amount
        self.save_artifact_inventory()
        self._update_artifact_palette()

    def add_artifact_to_inventory(self, artifact_name, amount=1):
        if artifact_name not in self.artifact_inventory:
            image_path = ""
            for item in getattr(self, "artifact_catalog", []):
                if item.get("name") == artifact_name:
                    image_path = item.get("image_path", "")
                    break
            self.artifact_inventory[artifact_name] = {"count": 0, "image_path": image_path}
            if artifact_name not in self.artifact_names:
                self.artifact_names.append(artifact_name)
        self.artifact_inventory[artifact_name]["count"] += amount
        self.save_artifact_inventory()
        self._update_artifact_palette()

    def remove_artifact_from_inventory(self, artifact_name, amount=1):
        # 유물을 인벤토리에서 꺼내고 CSV도 갱신한다.
        if artifact_name not in self.artifact_inventory:
            return False
        if self.artifact_inventory[artifact_name]["count"] < amount:
            return False
        self.artifact_inventory[artifact_name]["count"] -= amount
        self.save_artifact_inventory()
        self._update_artifact_palette()
        return True

    def add_room(self):
        # 돈이 충분할 때만 오른쪽으로 방을 하나 추가한다.
        if self.money < self.room_cost:
            return False

        last_room = self.rooms[-1]
        # 방끼리 붙어서 이어지도록 마지막 방의 오른쪽에 새 방을 둔다.
        next_x = last_room.rect.right
        new_room = MuseumRoom(len(self.rooms) + 1, next_x, self.base_y, self.room_width, self.room_height)
        self.rooms.append(new_room)
        self.money -= self.room_cost
        # 다음 방의 비용을 200씩 증가
        self.room_cost += 200
        return True

    def get_add_room_button_rect(self):
        # 마지막 방 옆에 "새 방 추가" 버튼을 배치한다.
        button_width = 80
        button_height = 80
        # 마지막 방의 오른쪽 끝 옆에 버튼을 배치한다.
        last_room = self.rooms[-1]
        button_x = last_room.rect.right - self.camera_x + 10
        button_y = self.base_y + (self.room_height - button_height) // 2
        return pygame.Rect(button_x, button_y, button_width, button_height)

    def get_room_screen_rect(self, room):
        # 카메라 좌표를 반영한 방의 화면 좌표를 반환한다.
        return room.rect.move(-self.camera_x, 0)

    def _ensure_deco_dict(self, room, idx):
        # 장식이 문자열로 남아있을 수 있으므로 dict로 변환하고 기본 transform을 보장한다.
        if idx < 0 or idx >= len(room.decorations):
            return None
        deco = room.decorations[idx]
        if isinstance(deco, dict):
            # 보장값 채우기
            deco.setdefault("x", 0.1 + idx * 0.2)
            deco.setdefault("y", 0.12)
            deco.setdefault("rotation", 0)
            deco.setdefault("scale", 1.0)
            return deco

        # 문자열일 경우 dict로 변환
        new_deco = {"name": str(deco), "image_path": "", "color": "", "x": 0.1 + idx * 0.2, "y": 0.12, "rotation": 0, "scale": 1.0}
        room.decorations[idx] = new_deco
        return new_deco

    def handle_event(self, event):
        # 탭 클릭, 버튼 클릭, 팔레트/방 드래그만 처리한다. (클릭 설치 제거)
        
        # 메시지 박스 알림 창 클릭으로 처리
        self.message_box.handle_event(event)
        
        # 다음 날로 가기 버튼 클릭 처리
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.next_day_button_rect and self.next_day_button_rect.collidepoint(event.pos):
                self.next_day_button_clicked = True
                print("[DEBUG] Next day button clicked!")
                return
        
        # 장식 클릭으로 선택 처리 (먼저 검사)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for room in self.rooms:
                for idx in range(len(room.decorations)):
                    rect = room.get_decoration_rect(idx, self.camera_x, self)
                    if rect and rect.collidepoint(event.pos):
                        self.selected_decoration = (room, idx)
                        print(f"[DEBUG] Selected decoration in room {room.room_id} idx={idx} via click at {event.pos}")
                        return
        # 상호작용 버튼 클릭 처리 (라디얼 버튼)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for btn in list(self.interaction_buttons):
                rect = btn.get("rect")
                if rect and rect.collidepoint(event.pos):
                    action = btn.get("action")
                    room = btn.get("room")
                    idx = btn.get("deco_index")
                    # 안전하게 장식이 존재하는지 확인
                    if not room or idx is None or idx >= len(room.decorations):
                        continue
                    if action == "position":
                        # 위치 조절 모드 시작: 누른 상태로 끌어다 놓는다.
                        deco_dict = self._ensure_deco_dict(room, idx)
                        if deco_dict is not None:
                            deco_rect = room.get_decoration_rect(idx, self.camera_x, self)
                            if deco_rect:
                                self.interaction_drag = (
                                    "move",
                                    room,
                                    idx,
                                    event.pos[0] - deco_rect.centerx,
                                    event.pos[1] - deco_rect.centery,
                                )
                        self.selected_decoration = (room, idx)
                        print(f"[DEBUG] Action 'position' start for room {room.room_id} idx={idx}")
                        # mark UI consumed so mouseup won't trigger drop logic
                        self._consumed_ui_click = True
                        return
                    elif action == "rotate":
                        # 원형 궤도 손잡이를 잡고 각도를 바꾸도록 함
                        deco_dict = self._ensure_deco_dict(room, idx)
                        if deco_dict is not None:
                            deco_rect = room.get_decoration_rect(idx, self.camera_x, self)
                            if deco_rect:
                                self.size_mode = None
                                self.rotation_mode = (room, idx)
                                self.interaction_drag = ("rotate", room, idx, deco_rect.centerx, deco_rect.centery)
                                print(f"[DEBUG] Start rotate-drag for room {room.room_id} idx={idx}")
                        self._consumed_ui_click = True
                        return
                    elif action == "close_rotate":
                        # 회전 모드 종료: 원형 궤도와 X 버튼을 숨기고 일반 버튼으로 복귀
                        if self.rotation_mode and self.rotation_mode[0] is room and self.rotation_mode[1] == idx:
                            self.rotation_mode = None
                        self.interaction_drag = None
                        self._consumed_ui_click = True
                        return
                    elif action == "size":
                        # 크기 모드로 진입: 커짐/작아짐 버튼만 표시한다.
                        self.rotation_mode = None
                        self.size_mode = (room, idx)
                        self._consumed_ui_click = True
                        return
                    elif action == "size_up":
                        deco_dict = self._ensure_deco_dict(room, idx)
                        if deco_dict is not None:
                            new_scale = min(2.0, float(deco_dict.get("scale", 1.0)) + 0.1)
                            deco_dict["scale"] = new_scale
                            print(f"[DEBUG] Size up room {room.room_id} idx={idx} -> scale={new_scale}")
                        self._consumed_ui_click = True
                        return
                    elif action == "size_down":
                        deco_dict = self._ensure_deco_dict(room, idx)
                        if deco_dict is not None:
                            new_scale = max(0.6, float(deco_dict.get("scale", 1.0)) - 0.1)
                            deco_dict["scale"] = new_scale
                            print(f"[DEBUG] Size down room {room.room_id} idx={idx} -> scale={new_scale}")
                        self._consumed_ui_click = True
                        return
                    elif action == "close_size":
                        if self.size_mode and self.size_mode[0] is room and self.size_mode[1] == idx:
                            self.size_mode = None
                        self._consumed_ui_click = True
                        return
                    elif action == "close_selection":
                        self.selected_decoration = None
                        self.rotation_mode = None
                        self.size_mode = None
                        self.interaction_drag = None
                        self._consumed_ui_click = True
                        return
                    elif action == "delete":
                        # 삭제
                        try:
                            del room.decorations[idx]
                        except Exception:
                            pass
                        # 선택 해제
                        if self.selected_decoration and self.selected_decoration[0] is room and self.selected_decoration[1] == idx:
                            self.selected_decoration = None
                        print(f"[DEBUG] Deleted decoration in room {room.room_id} idx={idx}")
                        self._consumed_ui_click = True
                        return
        elif event.type == pygame.MOUSEMOTION:
            # 회전 드래그 중이면 마우스 위치 기준으로 각도를 실시간 갱신
            if self.interaction_drag and self.interaction_drag[0] == "rotate":
                _, room, idx, center_x, center_y = self.interaction_drag
                if room in self.rooms and 0 <= idx < len(room.decorations):
                    new_rot = _angle_from_center((center_x, center_y), event.pos)
                    deco_dict = self._ensure_deco_dict(room, idx)
                    if deco_dict is not None:
                        deco_dict["rotation"] = new_rot
                        print(f"[DEBUG] Rotate-drag room {room.room_id} idx={idx} -> rotation={new_rot:.2f}")
                return

            # 이동 드래그 중이면 장식의 위치를 실시간 갱신
            if self.interaction_drag and self.interaction_drag[0] == "move":
                _, room, idx, offset_x, offset_y = self.interaction_drag
                if room in self.rooms and 0 <= idx < len(room.decorations):
                    mouse_x, mouse_y = event.pos
                    room_screen = room.get_screen_rect(self.camera_x)
                    deco = room.decorations[idx]
                    deco_size = min(48, int(room.rect.width * 0.12))
                    scale = float(deco.get("scale", 1.0)) if isinstance(deco, dict) else 1.0
                    draw_size = max(6, int(deco_size * scale))

                    desired_center_x = mouse_x - offset_x
                    desired_center_y = mouse_y - offset_y
                    desired_left = desired_center_x - draw_size // 2
                    desired_top = desired_center_y - draw_size // 2

                    interior_x = room_screen.left + 10
                    interior_w = max(10, room_screen.width - 20 - deco_size)
                    interior_y = room_screen.top + 10
                    interior_h = max(10, room_screen.height - 20 - deco_size)

                    rel_x = (desired_left - interior_x) / interior_w if interior_w > 0 else 0.0
                    rel_y = (desired_top - interior_y) / interior_h if interior_h > 0 else 0.0
                    rel_x = max(0.0, min(1.0, rel_x))
                    rel_y = max(0.0, min(1.0, rel_y))

                    deco_dict = self._ensure_deco_dict(room, idx)
                    if deco_dict is not None:
                        deco_dict["x"] = rel_x
                        deco_dict["y"] = rel_y
                        print(f"[DEBUG] Move-drag room {room.room_id} idx={idx} -> x={rel_x:.3f}, y={rel_y:.3f}")
                return

            return
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # 탭 메뉴 클릭 처리
            for idx, tab_name in enumerate(self.tabs):
                tab_x = 15 + idx * (self.tab_width + 8)
                tab_rect = pygame.Rect(tab_x, self.museum_height + 5, self.tab_width, self.tab_height)
                if tab_rect.collidepoint(event.pos):
                    self.selected_tab = idx
                    return
            
            # 팔레트 아이템 드래그 시작 (모든 탭 공통)
            palette_y = self.museum_height + self.tab_height + 10
            palette_x_start = 15
            inner_height = max(48, self.palette_height - self.tab_height - 20)
            item_size = inner_height
            item_spacing = 12

            if palette_y <= event.pos[1] < palette_y + item_size:
                # 팔레트 영역에서 드래그 시작 또는 알림 창 표시
                current_items = self.tab_items.get(self.selected_tab, [])
                for idx in range(len(current_items)):
                    x = palette_x_start + idx * (item_size + item_spacing)
                    item_rect = pygame.Rect(x, palette_y, item_size, item_size)
                    if item_rect.collidepoint(event.pos):
                        item = current_items[idx]
                        item_unlock = int(item.get("unlock", 0)) if isinstance(item, dict) else 0
                        
                        # 언락되지 않은 아이템: 알림창 표시
                        if item_unlock != 0:
                            item_name = item.get("name", "") if isinstance(item, dict) else str(item)
                            item_price = item.get("price", 0) if isinstance(item, dict) else 0
                            message = f"{item_name}\n을 구매하시겠습니까?\n\n가격: {item_price}"
                            self.message_box.buttons = ["예", "아니오"]
                            self.message_box.button_rects = self.message_box._create_button_rects()
                            self.message_box.title = "아이템 구매"
                            self.message_box.message = message
                            self.pending_purchase = (self.selected_tab, item, current_items)
                            
                            def purchase_callback(btn_idx):
                                if btn_idx == 0:
                                    self._process_purchase()
                                self.pending_purchase = None
                            
                            self.message_box.show(callback=purchase_callback)
                            return
                        
                        # 언락된 아이템: 드래그 시작
                        self.selected_palette_item[self.selected_tab] = idx
                        self.is_dragging = True
                        self.drag_start_pos = event.pos
                        self.drag_item = (self.selected_tab, item)
                        if self.selected_tab == 0:
                            self.dragging_artifact = ("palette", item)
                        else:
                            self.dragging_artifact = None
                        return
            
            # "새 방 추가" 버튼 클릭 처리
            add_button_rect = self.get_add_room_button_rect()
            if add_button_rect.collidepoint(event.pos):
                self.add_room()
                return
            
            # 방의 슬롯에서 유물 드래그 시작 (방에서 끌어내기)
            for room in self.rooms:
                slot = room.get_slot_rect(self.camera_x)
                if slot.collidepoint(event.pos):
                    # 슬롯에 유물이 있으면 드래그 시작
                    if room.artifact:
                        self.is_dragging = True
                        self.drag_start_pos = event.pos
                        self.drag_item = (0, room.artifact)  # 유물로 간주
                        self.dragging_artifact = ("room", room.artifact, room)
                        return
        
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            # 드래그 끝
            consumed_ui = getattr(self, '_consumed_ui_click', False)
            if consumed_ui:
                self._consumed_ui_click = False

            if self.is_dragging and self.drag_item and not consumed_ui:
                tab_idx, item_data = self.drag_item
                drop_handled = False
                
                if self.dragging_artifact:
                    source, artifact_name = self.dragging_artifact[0:2]
                    
                    # 방 영역에 드롭되었는지 확인 (화면 좌표 기준)
                    for room in self.rooms:
                        room_screen_rect = self.get_room_screen_rect(room)
                        if room_screen_rect.collidepoint(event.pos):
                            # 팔레트 → 방: 유물 설치
                            if source == "palette":
                                if not room.artifact and artifact_name and self.remove_artifact_from_inventory(artifact_name, 1):
                                    room.artifact = artifact_name
                                    drop_handled = True
                            # 방 → 방: 유물 교환
                            elif source == "room":
                                source_room = self.dragging_artifact[2] if len(self.dragging_artifact) > 2 else None
                                if source_room and source_room != room:
                                    temp = room.artifact
                                    room.artifact = source_room.artifact
                                    source_room.artifact = temp
                                    drop_handled = True
                            break
                    
                    # 하단 UI 영역에 드롭: 방 → 인벤토리 반환
                    if not drop_handled and source == "room":
                        lower_ui_area = pygame.Rect(0, self.museum_height, self.screen_width, self.palette_height)
                        if lower_ui_area.collidepoint(event.pos):
                            # 방에서 드래그한 유물을 반환
                            source_room = self.dragging_artifact[2] if len(self.dragging_artifact) > 2 else None
                            if source_room and artifact_name:
                                # 인벤토리 +1
                                self.add_artifact_to_inventory(artifact_name, 1)
                                source_room.artifact = None
                                drop_handled = True
                    
                # 다른 탭(벽지, 천장, 바닥, 장식) 드래그도 카메라 보정 적용
                elif tab_idx != 0:
                    for room in self.rooms:
                        screen_rect = room.get_screen_rect(self.camera_x)
                        if screen_rect.collidepoint(event.pos):
                            if tab_idx == 1:  # 벽지
                                            room.wallpaper = self._parse_rgb_color(item_data.get("color") if isinstance(item_data, dict) else item_data)
                            elif tab_idx == 2:  # 천장
                                            room.ceiling = self._parse_rgb_color(item_data.get("color") if isinstance(item_data, dict) else item_data)
                            elif tab_idx == 3:  # 바닥
                                            room.floor = self._parse_rgb_color(item_data.get("color") if isinstance(item_data, dict) else item_data)
                            elif tab_idx == 4:  # 장식
                                if len(room.decorations) < 3:
                                    # 저장 시 dict 형태로 저장하여 이미지 경로와 색상 정보를 보존
                                    if isinstance(item_data, dict):
                                        new_deco = dict(item_data)
                                    else:
                                        new_deco = {"name": str(item_data), "image_path": "", "color": ""}
                                    # 기본 변형 속성
                                    new_deco.setdefault("x", 0.1 + len(room.decorations) * 0.2)
                                    new_deco.setdefault("y", 0.12)
                                    new_deco.setdefault("rotation", 0)
                                    new_deco.setdefault("scale", 1.0)
                                    room.decorations.append(new_deco)
                                    print(f"[DEBUG] Added decoration to room {room.room_id}: {new_deco}")
                            drop_handled = True
                            break
            
            self.is_dragging = False
            self.drag_start_pos = None
            self.drag_item = None
            self.dragging_artifact = None
            # 장식 드래그 중이면 해제
            self.dragging_decoration = None
            # 라디얼 인터랙션 드래그 상태 해제
            self.interaction_drag = None
            # size/rotate 모드는 버튼을 닫을 때까지 유지한다.
            # 회전 모드가 아닌 일반 드래그를 마쳤을 때도 선택 상태는 유지한다.
            if consumed_ui:
                return
        
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_n:
                self.add_room()

    def update(self):
        # 카메라를 좌우로 움직여 횡스크롤처럼 방을 탐색한다.
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.camera_x -= self.camera_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.camera_x += self.camera_speed

        # 카메라가 음수가 되지 않도록 하고, 마지막 방이 화면 오른쪽 끝에 보이도록 제한한다.
        max_x = self.max_camera_x()
        self.camera_x = max(0, min(self.camera_x, max_x))

        # 디버그: 카메라가 최대에 도달했을 때 방들의 월드 좌표를 출력
        '''if abs(self.camera_x - max_x) < 1 and max_x > 0:
            room_positions = [(r.room_id, r.rect.x, r.rect.right) for r in self.rooms]
            print(f"[DEBUG] camera_x={self.camera_x:.1f}, max_x={max_x:.1f}, rooms={room_positions}")'''

    def max_camera_x(self):
        # 마지막 방이 화면 오른쪽 끝에 약간 여유있게 보이도록 카메라 최대값을 계산한다.
        # 식: (마지막 방의 오른쪽 끝 - 화면 너비 + 여유값)
        if len(self.rooms) == 0:
            return 0
        last_room = self.rooms[-1]
        max_camera = (last_room.rect.x + last_room.rect.width) - self.screen_width//2 - last_room.rect.width//2
        return max(0, max_camera)

    def draw_hud(self, screen):
        # 좌측 상단의 기본 텍스트(제목/가이드 등)는 UI를 간결하게 하기 위해 숨깁니다.

        # 좌측 HUD 텍스트는 화면을 지저분하게 하므로 기본 표시를 숨깁니다.
        # 필요하면 이후에 다시 간단한 도움말으로 대체할 수 있습니다.

        # 우측 상단에 보유 자금 큰 버전으로 표시
        money_box_width = 280
        money_box_height = 118
        money_box_x = self.screen_width - money_box_width - 20
        money_box_y = 18
        money_box_rect = pygame.Rect(money_box_x, money_box_y, money_box_width, money_box_height)
        
        # 배경 박스 (베이지색)
        _draw_vintage_card(screen, money_box_rect, fill=VINTAGE_PALETTE["paper"], accent=VINTAGE_PALETTE["border"], radius=16)
        
        # 레이블
        label_text = self.small_font.render("보유 자금", True, (120, 90, 40))
        label_rect = label_text.get_rect(midtop=(money_box_x + money_box_width // 2, money_box_y + 10))
        screen.blit(label_text, label_rect)
        
        # 금액 (큰 폰트, 황금색) - 가능한 경우 전달된 폰트 소스를 사용하고, 실패 시 기본 폰트 사용
        try:
            money_font = _resolve_font(self.font_source, 34)
        except Exception:
            money_font = pygame.font.Font(None, 32)
        money_amount_text = money_font.render(f"{self.money} G", True, VINTAGE_PALETTE["gold"])
        money_amount_rect = money_amount_text.get_rect(midbottom=(money_box_x + money_box_width // 2, money_box_y + money_box_height - 12))
        screen.blit(money_font.render(str(self.money), True, (255, 255, 255)), money_amount_rect.move(1, 1))
        screen.blit(money_amount_text, money_amount_rect)
        
        # 다음 날로 가기 버튼 (머니 박스 아래)
        button_width = 260
        button_height = 54
        button_x = money_box_x + 10
        button_y = money_box_y + money_box_height + 16
        self.next_day_button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
        
        # 마우스 위에 있으면 밝은 색
        mouse_pos = pygame.mouse.get_pos()
        if self.next_day_button_rect.collidepoint(mouse_pos):
            button_color = VINTAGE_PALETTE["gold_bright"]
            border_width = 3
        else:
            button_color = (213, 188, 145)
            border_width = 2
        
        # 버튼 배경 및 테두리
        _draw_panel(screen, self.next_day_button_rect, button_color, VINTAGE_PALETTE["border"], border_width=border_width, radius=12, shadow_offset=(4, 5), shadow_alpha=68)
        
        # 버튼 텍스트
        button_text = self.small_font.render("다음 날로 가기", True, (80, 60, 30))
        button_text_rect = button_text.get_rect(center=self.next_day_button_rect.center)
        screen.blit(self.small_font.render("다음 날로 가기", True, (255, 255, 255)), button_text_rect.move(1, 1))
        screen.blit(button_text, button_text_rect)

    def draw_tab_menu(self, screen):
        # 하단에 탭 메뉴를 그린다. (유물, 벽지, 천장, 바닥, 장식)
        tab_y = self.museum_height + 5
        tab_x_start = 15
        
        for idx, tab_name in enumerate(self.tabs):
            tab_x = tab_x_start + idx * (self.tab_width + 8)
            tab_rect = pygame.Rect(tab_x, tab_y, self.tab_width, self.tab_height)
            
            # 선택된 탭은 밝은 색, 아닌 탭은 어두운 색
            if idx == self.selected_tab:
                tab_color = VINTAGE_PALETTE["gold_bright"]
                border_color = VINTAGE_PALETTE["border"]
                border_width = 3
                # 그림자 효과
                shadow_rect = tab_rect.copy()
                shadow_rect.y += 2
                pygame.draw.rect(screen, (150, 120, 80, 100), shadow_rect, border_radius=4)
            else:
                tab_color = (214, 194, 170)
                border_color = VINTAGE_PALETTE["border_soft"]
                border_width = 1
            
            _draw_panel(screen, tab_rect, tab_color, border_color, border_width=border_width, radius=8, shadow_offset=(2, 3), shadow_alpha=36)
            
            # 탭 이름 렌더링
            text = self.small_font.render(tab_name, True, VINTAGE_PALETTE["text"])
            text_rect = text.get_rect(center=tab_rect.center)
            screen.blit(text, text_rect)

    def draw_palette(self, screen):
        # 선택된 탭에 따라 팔레트를 그린다.
        palette_y = self.museum_height + self.tab_height + 10
        palette_x_start = 15
        # 팔레트 내부 높이에 맞춰 아이템을 정사각형으로 크게 만든다.
        inner_height = max(48, self.palette_height - self.tab_height - 20)
        item_size = inner_height
        item_spacing = 12
        
        # 현재 탭의 아이템 목록 가져오기
        current_items = self.tab_items.get(self.selected_tab, [])
        selected_idx = self.selected_palette_item.get(self.selected_tab, 0)
        palette_back = pygame.Rect(10, palette_y - 6, self.screen_width - 20, item_size + 20)
        _draw_vintage_card(screen, palette_back, fill=VINTAGE_PALETTE["panel"], accent=VINTAGE_PALETTE["border_soft"], radius=14, shadow_alpha=60)
        
        for idx, item in enumerate(current_items):
            x = palette_x_start + idx * (item_size + item_spacing)
            y = palette_y
            item_rect = pygame.Rect(x, y, item_size, item_size)
            
            # 그림자 효과
            shadow_rect = item_rect.copy()
            shadow_rect.topleft = (item_rect.x + 2, item_rect.y + 2)
            pygame.draw.rect(screen, (120, 100, 70, 100), shadow_rect, border_radius=8)
            
            # 선택된 아이템은 강조 색상
            if idx == selected_idx:
                bg_color = (252, 240, 215)
                border_color = VINTAGE_PALETTE["gold"]
                border_width = 4
            else:
                bg_color = VINTAGE_PALETTE["paper_soft"]
                border_color = VINTAGE_PALETTE["border_soft"]
                border_width = 2
            
            # 항목 배경
            _draw_panel(screen, item_rect, bg_color, border_color, border_width=border_width, radius=10, shadow_offset=(2, 3), shadow_alpha=40)
            
            # 아이템 표시: 이미지가 있으면 이미지, 없으면 네모로 처리한다.
            if isinstance(item, str):
                artifact_data = self.artifact_inventory.get(item, {})
                image_path = artifact_data.get("image_path", "") if isinstance(artifact_data, dict) else ""
                artifact_image = self.load_artifact_image(image_path)

                if artifact_image:
                    scaled_image = pygame.transform.scale(artifact_image, (item_size - 22, item_size - 36))
                    screen.blit(scaled_image, scaled_image.get_rect(center=(item_rect.centerx, item_rect.centery - 8)))
                else:
                    inner_rect = pygame.Rect(item_rect.x + 6, item_rect.y + 6, item_size - 12, item_size - 12)
                    pygame.draw.rect(screen, (220, 210, 190), inner_rect, border_radius=6)
                    pygame.draw.rect(screen, (120, 100, 70), inner_rect, 2, border_radius=6)
                label_surface = self.small_font.render(str(item), True, VINTAGE_PALETTE["text"])
                label_rect = label_surface.get_rect(midbottom=(item_rect.centerx, item_rect.bottom - 6))
                screen.blit(label_surface, label_rect)
            else:
                # CSV 기반 아이템 (벽지, 천장, 바닥, 장식)
                item_name = item.get("name", "") if isinstance(item, dict) else str(item)
                item_color = self._parse_rgb_color(item.get("color") if isinstance(item, dict) else None, (220, 220, 220))
                item_price = item.get("price", 0) if isinstance(item, dict) else 0
                item_unlock = int(item.get("unlock", 0)) if isinstance(item, dict) else 0
                color_rect = pygame.Rect(item_rect.x + 6, item_rect.y + 6, item_size - 12, item_size - 12)
                pygame.draw.rect(screen, item_color, color_rect, border_radius=6)
                pygame.draw.rect(screen, (100, 100, 100), color_rect, 2, border_radius=6)
                label_surface = self.small_font.render(item_name, True, VINTAGE_PALETTE["text"])
                label_rect = label_surface.get_rect(midbottom=(item_rect.centerx, item_rect.bottom - 6))
                screen.blit(label_surface, label_rect)
                price_surface = self.small_font.render(str(item_price), True, VINTAGE_PALETTE["gold"])
                price_rect = price_surface.get_rect(midtop=(item_rect.centerx, item_rect.top + 6))
                screen.blit(price_surface, price_rect)
                
                # 언락되지 않은 아이템에 락 표시
                if item_unlock != 0:
                    # 회색 반투명 오버레이
                    overlay_surface = pygame.Surface((item_size, item_size), pygame.SRCALPHA)
                    overlay_surface.fill((80, 80, 80, 180))
                    screen.blit(overlay_surface, (item_rect.x, item_rect.y))
                    
                    # lock.png 이미지 렌더링
                    if self.lock_image:
                        lock_size = int(item_size * 0.6)
                        scaled_lock = pygame.transform.smoothscale(self.lock_image, (lock_size, lock_size))
                        lock_rect = scaled_lock.get_rect(center=item_rect.center)
                        screen.blit(scaled_lock, lock_rect)

    def draw_add_room_button(self, screen):
        # 마지막 방 옆에 "새 방 추가" 버튼을 그린다.
        button_rect = self.get_add_room_button_rect()
        
        # 화면 범위를 벗어나지 않도록 확인
        if button_rect.x < 0 or button_rect.x + button_rect.width > self.screen_width:
            return
        
        # 마우스 위에 있으면 밝은 색, 아니면 기본 색
        mouse_pos = pygame.mouse.get_pos()
        if button_rect.collidepoint(mouse_pos):
            button_color = VINTAGE_PALETTE["gold_bright"]
            border_width = 3
        else:
            button_color = VINTAGE_PALETTE["gold"]
            border_width = 2
        
        # 버튼 배경
        _draw_panel(screen, button_rect, button_color, VINTAGE_PALETTE["border"], border_width=border_width, radius=14, shadow_offset=(4, 5), shadow_alpha=65)
        
        # 버튼 텍스트: "새 방\n추가"
        line1 = self.small_font.render("새 방", True, (30, 30, 30))
        line2 = self.small_font.render("추가", True, (30, 30, 30))
        line1_rect = line1.get_rect(center=(button_rect.centerx, button_rect.centery - 15))
        line2_rect = line2.get_rect(center=(button_rect.centerx, button_rect.centery + 10))
        screen.blit(self.small_font.render("새 방", True, (255, 255, 255)), line1_rect.move(1, 1))
        screen.blit(self.small_font.render("추가", True, (255, 255, 255)), line2_rect.move(1, 1))
        screen.blit(line1, line1_rect)
        screen.blit(line2, line2_rect)
        
        # 가격 표시
        cost_text = self.small_font.render(f"{self.room_cost} G", True, VINTAGE_PALETTE["red"])
        cost_rect = cost_text.get_rect(center=(button_rect.centerx, button_rect.bottom - 12))
        screen.blit(cost_text, cost_rect)

    def draw_drag_preview(self, screen):
        # 드래그 중인 아이템의 시각적 피드백을 표시한다.
        if self.is_dragging and self.drag_item:
            tab_idx, item_data = self.drag_item
            mouse_pos = pygame.mouse.get_pos()
            inner_height = max(48, self.palette_height - self.tab_height - 20)
            preview_size = inner_height
            preview_rect = pygame.Rect(mouse_pos[0] - preview_size // 2, mouse_pos[1] - preview_size // 2, preview_size, preview_size)
            
            # 반투명 배경
            preview_surface = pygame.Surface((preview_size, preview_size), pygame.SRCALPHA)
            preview_surface.fill((200, 200, 200, 150))
            screen.blit(preview_surface, preview_rect.topleft)
            
            # 테두리
            pygame.draw.rect(screen, (100, 100, 100), preview_rect, 2)
            
            # 아이템 표시
            if isinstance(item_data, str):
                artifact_data = self.artifact_inventory.get(item_data, {})
                image_path = artifact_data.get("image_path", "") if isinstance(artifact_data, dict) else ""
                artifact_image = self.load_artifact_image(image_path)

                if artifact_image:
                    scaled_image = pygame.transform.scale(artifact_image, (preview_size - 12, preview_size - 12))
                    screen.blit(scaled_image, scaled_image.get_rect(center=preview_rect.center))
                else:
                    inner_rect = pygame.Rect(preview_rect.x + 6, preview_rect.y + 6, preview_size - 12, preview_size - 12)
                    pygame.draw.rect(screen, (220, 210, 190), inner_rect, border_radius=6)
                    pygame.draw.rect(screen, (120, 100, 70), inner_rect, 2, border_radius=6)
            else:
                # CSV 기반 아이템
                item_name = item_data.get("name", "") if isinstance(item_data, dict) else str(item_data)
                item_color = self._parse_rgb_color(item_data.get("color") if isinstance(item_data, dict) else None, (220, 220, 220))
                item_unlock = int(item_data.get("unlock", 0)) if isinstance(item_data, dict) else 0
                color_rect = pygame.Rect(preview_rect.x + 5, preview_rect.y + 5, preview_size - 10, preview_size - 10)
                pygame.draw.rect(screen, item_color, color_rect)
                label_surface = self.small_font.render(item_name, True, (60, 50, 30))
                label_rect = label_surface.get_rect(center=(preview_rect.centerx, preview_rect.centery))
                screen.blit(label_surface, label_rect)
                
                # 언락되지 않은 아이템에 락 표시
                if item_unlock != 0:
                    # 회색 반투명 오버레이
                    overlay_surface = pygame.Surface((preview_size, preview_size), pygame.SRCALPHA)
                    overlay_surface.fill((80, 80, 80, 180))
                    screen.blit(overlay_surface, (preview_rect.x, preview_rect.y))
                    
                    # lock.png 이미지 렌더링
                    if self.lock_image:
                        lock_size = int(preview_size * 0.6)
                        scaled_lock = pygame.transform.smoothscale(self.lock_image, (lock_size, lock_size))
                        lock_rect = scaled_lock.get_rect(center=preview_rect.center)
                        screen.blit(scaled_lock, lock_rect)

    def draw(self, screen):
        # 배경 하늘과 바닥을 그리고, 각 방과 UI를 차례로 그린다.
        # 화면을 매 프레임 지워서 잔상이 남지 않게 한다.
        _draw_parchment_background(screen, screen.get_rect())
        
        # 상단 박물관 영역 (하늘색 그라데이션 효과)
        _draw_sky_decorations(screen, self.screen_width, self.museum_height, 0.0)
        
        # 땅 레이어 그리기 (방들의 바닥)
        ground_y = self.base_y + self.room_height
        ground_color = (168, 137, 94)
        pygame.draw.rect(screen, ground_color, (0, ground_y, self.screen_width, self.museum_height - ground_y))
        # 땅 위의 경계선
        pygame.draw.line(screen, (124, 96, 60), (0, ground_y), (self.screen_width, ground_y), 3)
        
        # 각 방을 그린다.
        # 프레임마다 상호작용 버튼 목록 초기화
        self.interaction_buttons = []
        self.decoration_ui_surface = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        for room in self.rooms:
            room.draw(screen, self.camera_x, self)
            if getattr(room, "artifact", None):
                artifact_data = self.artifact_inventory.get(room.artifact, {})
                image_path = artifact_data.get("image_path", "") if isinstance(artifact_data, dict) else ""
                artifact_image = self.load_artifact_image(image_path)
                slot_rect = room.get_slot_rect(self.camera_x)
                pygame.draw.rect(screen, VINTAGE_PALETTE["paper_soft"], slot_rect, border_radius=10)
                pygame.draw.rect(screen, VINTAGE_PALETTE["border"], slot_rect, 2, border_radius=10)
                if artifact_image:
                    image_size = min(slot_rect.width - 12, slot_rect.height - 12, 132)
                    scaled_image = pygame.transform.scale(artifact_image, (image_size, image_size))
                    image_rect = scaled_image.get_rect(center=slot_rect.center)
                    screen.blit(scaled_image, image_rect)
        screen.blit(self.decoration_ui_surface, (0, 0))
        
        # 새 방 추가 버튼을 방과 함께 그린다.
        self.draw_add_room_button(screen)
        
        # 하단 팔레트 영역 (베이지색 배경)
        pygame.draw.rect(screen, VINTAGE_PALETTE["panel"], (0, self.museum_height, self.screen_width, self.palette_height))
        pygame.draw.line(screen, VINTAGE_PALETTE["border_soft"], (0, self.museum_height), (self.screen_width, self.museum_height), 3)
        
        # 하단 UI 요소들을 그린다.
        self.draw_tab_menu(screen)
        self.draw_palette(screen)
        
        # 드래그 피드백 표시
        self.draw_drag_preview(screen)
        
        # HUD 정보 표시 (좌측/우측 상단)
        self.draw_hud(screen)
        
        # 알림 창 표시
        self.message_box.draw(screen)
        _draw_vignette(screen, alpha=24)
