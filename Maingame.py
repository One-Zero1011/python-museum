import csv
import json
import os
import random

import pygame

import Operation
import Setting


def fontSetting(fontPath, size):
    return pygame.font.Font(fontPath, size)


NeoDunggeunmoProFont = "assets/font/NeoDunggeunmoPro-Regular.ttf"
pygame.init()


class Auction:
    def __init__(self, museum_setup, width, height, font, small_font):
        self.museum_setup = museum_setup
        self.width = width
        self.height = height
        self.font = pygame.font.Font(font, 32) if isinstance(font, str) else font
        self.small_font = pygame.font.Font(small_font, 18) if isinstance(small_font, str) else small_font
        self.player_money = max(0, getattr(self.museum_setup, "money", 0))

        self.artifact_grades = {}
        csv_path = os.path.join("assets", "data", "artifacts.csv")
        if os.path.exists(csv_path):
            for encoding in ("utf-8-sig", "utf-8", "cp949"):
                try:
                    with open(csv_path, newline="", encoding=encoding) as f:
                        reader = csv.DictReader(f)
                        parsed = {}
                        for row in reader:
                            name = (row.get("name") or "").strip()
                            grade = (row.get("grade") or "C").strip()
                            if name:
                                parsed[name] = grade
                        if parsed:
                            self.artifact_grades = parsed
                            break
                except UnicodeDecodeError:
                    continue
                except Exception:
                    self.artifact_grades = {}
                    break

        catalog = getattr(self.museum_setup, "artifact_names", []) or []
        if not catalog and self.artifact_grades:
            catalog = list(self.artifact_grades.keys())
        if catalog:
            lot_count = min(len(catalog), random.randint(1, 3))
            self.items = random.sample(catalog, lot_count)
        else:
            self.items = []
        self.current = 0
        self.done = False

        self.base_time_seconds = 18
        self.timer = 0
        self.duration = self.base_time_seconds * 60
        self.bid = 0
        self.min_increment = 50
        self.highest_bidder = None
        self.bid_history = []

        if self.player_money < 1000:
            self.ai_count = 2
            self.min_increment = 25
            self.ai_budget_low = 0.55
            self.ai_budget_high = 0.90
            self.ai_cooldown_range = (170, 280)
            self.ai_bid_aggression = (0.01, 0.03, 0.08)
        elif self.player_money < 5000:
            self.ai_count = 3
            self.min_increment = 50
            self.ai_budget_low = 0.75
            self.ai_budget_high = 1.10
            self.ai_cooldown_range = (150, 250)
            self.ai_bid_aggression = (0.015, 0.04, 0.10)
        elif self.player_money < 15000:
            self.ai_count = 4
            self.min_increment = 80
            self.ai_budget_low = 0.95
            self.ai_budget_high = 1.30
            self.ai_cooldown_range = (130, 220)
            self.ai_bid_aggression = (0.02, 0.05, 0.12)
        else:
            self.ai_count = 5
            self.min_increment = 120
            self.ai_budget_low = 1.10
            self.ai_budget_high = 1.55
            self.ai_cooldown_range = (115, 190)
            self.ai_bid_aggression = (0.025, 0.06, 0.15)

        self.ai_bidders = []
        for i in range(self.ai_count):
            if self.player_money > 0:
                budget_floor = max(300, int(self.player_money * self.ai_budget_low))
                budget_ceiling = max(budget_floor + 1, int(self.player_money * self.ai_budget_high))
                budget = random.randint(budget_floor, budget_ceiling)
            else:
                budget = random.randint(300, 1500)
            self.ai_bidders.append(
                {
                    "name": f"AI{i + 1}",
                    "budget": budget,
                    "last_bid": -999,
                    "cooldown": random.randint(*self.ai_cooldown_range),
                    "temperament": random.choice(("cautious", "steady", "bold")),
                    "max_spend_ratio": random.uniform(0.72, 0.96),
                }
            )

        self.input_active = False
        self.input_text = ""
        self.input_error = ""
        self.bid_button_rect = pygame.Rect(0, 0, 0, 0)

        if self.items:
            self._start_item()
        else:
            self.done = True

    def _start_item(self):
        self.bid_history.clear()
        start_base = max(200, int(self.player_money * random.uniform(0.06, 0.14)))
        start_base += random.randint(0, max(100, self.min_increment * 2))
        self.bid = start_base
        self.highest_bidder = None
        self.timer = 0
        self.duration = self.base_time_seconds * 60 + random.randint(-60, 120)
        self.duration = max(10 * 60, self.duration)
        self.input_text = ""
        self.input_error = ""

    def _format_time(self, frames):
        secs = max(0, frames // 60)
        return f"{secs}s"

    def update(self):
        if self.done:
            return

        self.timer += 1
        lot = self.items[self.current]
        lot_grade = self.artifact_grades.get(lot, "C")
        grade_mult = {"S": 1.6, "A": 1.35, "B": 1.12, "C": 0.9, "D": 0.7}
        grade_multiplier = grade_mult.get(lot_grade, 1.0)

        if self.timer < self.duration and self.timer % 12 != 0:
            return

        ai_order = self.ai_bidders[:]
        random.shuffle(ai_order)
        for ai in ai_order:
            if self.timer - ai["last_bid"] < ai["cooldown"]:
                continue

            time_left = max(0, self.duration - self.timer) / 60
            if time_left > 8:
                base_urgency = self.ai_bid_aggression[0]
            elif time_left > 3:
                base_urgency = self.ai_bid_aggression[1]
            else:
                base_urgency = self.ai_bid_aggression[2]
            temperament_mult = {"cautious": 0.75, "steady": 1.0, "bold": 1.2}
            urgency = base_urgency * grade_multiplier * temperament_mult.get(ai["temperament"], 1.0)

            max_spend = int(ai["budget"] * ai["max_spend_ratio"])
            min_allowed_bid = self.bid + self.min_increment
            if random.random() >= urgency or min_allowed_bid >= max_spend:
                continue

            jump_steps = 1
            if ai["temperament"] == "steady" and random.random() < 0.20:
                jump_steps = 2
            elif ai["temperament"] == "bold" and random.random() < 0.35:
                jump_steps = 2
            elif ai["temperament"] == "bold" and random.random() < 0.08:
                jump_steps = 3

            increment = self.min_increment * jump_steps
            increment = min(increment, max_spend - self.bid)
            if increment <= 0:
                continue

            self.bid += increment
            ai["last_bid"] = self.timer
            self.highest_bidder = ai["name"]
            self.bid_history.insert(0, (ai["name"], int(self.bid), self._format_time(self.timer)))
            if self.duration - self.timer < 3 * 60:
                self.duration += 2 * 60
            break

        if self.timer < self.duration:
            return

        artifact = self.items[self.current]
        if self.highest_bidder == "Player":
            cost = int(self.bid)
            self.museum_setup.money = max(0, getattr(self.museum_setup, "money", 0) - cost)
            add_to_inventory = getattr(self.museum_setup, "add_artifact_to_inventory", None)
            if callable(add_to_inventory):
                add_to_inventory(artifact, 1)
            else:
                inventory = getattr(self.museum_setup, "artifact_inventory", None)
                if inventory is not None:
                    inventory.setdefault(artifact, {"count": 0})
                    inventory[artifact]["count"] = inventory[artifact].get("count", 0) + 1
            print(f"[DEBUG] Player won {artifact} for {cost}")
        else:
            print(f"[DEBUG] {self.highest_bidder or 'NoOne'} won {artifact} at {self.bid}")

        self.current += 1
        if self.current >= len(self.items):
            self.done = True
        else:
            self._start_item()

    def handle_event(self, event):
        if self.done:
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.bid_button_rect.collidepoint(event.pos):
                self.input_active = True
                self.input_error = ""
                if not self.input_text:
                    self.input_text = str(self.bid + self.min_increment)
                return

        if not self.input_active or event.type != pygame.KEYDOWN:
            return

        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            try:
                amount = int(self.input_text) if self.input_text else 0
            except ValueError:
                amount = 0

            player_money = max(0, getattr(self.museum_setup, "money", 0))
            min_allowed = self.bid + self.min_increment
            if amount >= min_allowed and amount <= player_money:
                self.bid = amount
                self.highest_bidder = "Player"
                self.bid_history.insert(0, ("Player", int(self.bid), self._format_time(self.timer)))
                if self.duration - self.timer < 3 * 60:
                    self.duration += 3 * 60
                self.input_error = ""
                print(f"[DEBUG] Player bid {amount}")
                self.input_active = False
                self.input_text = ""
            else:
                self.input_error = f"Bid between {min_allowed} G and {player_money} G."
                print(f"[DEBUG] Invalid bid {amount}. must be >= {min_allowed} and <= {player_money}")
        elif event.key == pygame.K_BACKSPACE:
            self.input_text = self.input_text[:-1]
        elif event.key == pygame.K_ESCAPE:
            self.input_active = False
            self.input_text = ""
            self.input_error = ""
        elif event.unicode.isdigit() and len(self.input_text) < 10:
            self.input_text += event.unicode

    def draw(self, screen):
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((8, 10, 14, 200))
        screen.blit(overlay, (0, 0))

        title = self.font.render("LIVE AUCTION", True, (255, 230, 200))
        screen.blit(title, (40, 28))

        if self.done:
            done_s = self.small_font.render("경매 종료 - 설계 모드로 복귀합니다.", True, (230, 230, 230))
            screen.blit(done_s, (40, 96))
            return

        lot = self.items[self.current]
        card_w, card_h = 520, 220
        card_x, card_y = 40, 96
        pygame.draw.rect(screen, (245, 240, 232), (card_x, card_y, card_w, card_h), border_radius=10)
        pygame.draw.rect(screen, (160, 130, 70), (card_x, card_y, card_w, card_h), 3, border_radius=10)
        lot_title = self.font.render(str(lot), True, (60, 50, 30))
        screen.blit(lot_title, (card_x + 16, card_y + 14))

        price_box = pygame.Rect(card_x + card_w - 220, card_y + 20, 200, 90)
        pygame.draw.rect(screen, (40, 40, 48), price_box, border_radius=8)
        pygame.draw.rect(screen, (220, 190, 120), price_box, 3, border_radius=8)
        price_s = self.font.render(f"{int(self.bid)}원", True, (255, 245, 210))
        screen.blit(price_s, price_s.get_rect(center=price_box.center))

        highest_bidder = self.highest_bidder or "없음"
        hb = self.small_font.render(f"최고 입찰자: {highest_bidder}", True, (30, 30, 30))
        screen.blit(hb, (card_x + 16, card_y + 70))

        time_left = max(0, self.duration - self.timer)
        timer_s = self.font.render(self._format_time(time_left), True, (240, 220, 180))
        screen.blit(timer_s, (card_x + 16, card_y + 120))

        panel_x = card_x + card_w + 24
        panel_y = card_y
        for i, ai in enumerate(self.ai_bidders):
            y = panel_y + i * 48
            pygame.draw.rect(screen, (36, 34, 40), (panel_x, y, 300, 40), border_radius=8)
            name_s = self.small_font.render(ai["name"], True, (220, 220, 220))
            budget_s = self.small_font.render(f"예산: {ai['budget']}원", True, (200, 200, 180))
            screen.blit(name_s, (panel_x + 12, y + 6))
            screen.blit(budget_s, (panel_x + 140, y + 8))

        bid_btn = pygame.Rect(self.width - 260, 32, 220, 44)
        pygame.draw.rect(screen, (220, 200, 160), bid_btn, border_radius=10)
        pygame.draw.rect(screen, (160, 130, 70), bid_btn, 3, border_radius=10)
        bid_label = self.small_font.render("입찰하기 (금액 입력)", True, (40, 30, 20))
        screen.blit(bid_label, bid_label.get_rect(center=bid_btn.center))

        hist_x = 40
        hist_y = card_y + card_h + 18
        for idx, (who, amount, at) in enumerate(self.bid_history[:6]):
            y = hist_y + idx * 26
            line = self.small_font.render(f"{who}: {amount}원 ({at})", True, (220, 220, 220))
            screen.blit(line, (hist_x, y))

        if self.input_active:
            input_w = 420
            input_h = 92
            input_x = (self.width - input_w) // 2
            input_y = (self.height - input_h) // 2
            pygame.draw.rect(screen, (18, 18, 22, 220), (input_x - 6, input_y - 6, input_w + 12, input_h + 12))
            pygame.draw.rect(screen, (250, 250, 248), (input_x, input_y, input_w, input_h), border_radius=10)
            prompt = self.small_font.render("입찰할 금액을 입력하세요. Enter로 확정", True, (30, 30, 30))
            screen.blit(prompt, (input_x + 12, input_y + 12))
            display_text = self.font.render(self.input_text if self.input_text else "", True, (20, 20, 20))
            screen.blit(display_text, (input_x + 12, input_y + 48))

        timer_left = max(0, (self.duration - self.timer) // 60)
        t_s = self.small_font.render(f"남은 시간: {timer_left}초", True, (220, 220, 220))
        screen.blit(t_s, (40, 240))


    def draw(self, screen):
        palette = Setting.VINTAGE_PALETTE
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((18, 14, 12, 206))
        screen.blit(overlay, (0, 0))

        stage_rect = pygame.Rect(28, 24, self.width - 56, self.height - 48)
        Setting._draw_vintage_card(screen, stage_rect, fill=palette["panel"], accent=palette["border"], radius=20)

        title = self.font.render("Evening Auction", True, palette["text"])
        subtitle = self.small_font.render("Bid on pieces from today's collection.", True, palette["muted"])
        screen.blit(title, (stage_rect.x + 24, stage_rect.y + 18))
        screen.blit(subtitle, (stage_rect.x + 26, stage_rect.y + 58))

        bid_btn = pygame.Rect(stage_rect.right - 244, stage_rect.y + 18, 220, 44)
        self.bid_button_rect = bid_btn
        pygame.draw.rect(screen, palette["gold"], bid_btn, border_radius=12)
        pygame.draw.rect(screen, palette["border"], bid_btn, 2, border_radius=12)
        bid_label = self.small_font.render("Place Bid", True, palette["text"])
        screen.blit(bid_label, bid_label.get_rect(center=bid_btn.center))

        if self.done:
            done_panel = pygame.Rect(stage_rect.x + 28, stage_rect.y + 108, stage_rect.w - 56, 140)
            Setting._draw_vintage_card(screen, done_panel, fill=palette["paper"], accent=palette["gold"], radius=18)
            done_title = self.font.render("Auction Closed", True, palette["text"])
            done_copy = self.small_font.render("Returning to the museum planning floor.", True, palette["muted"])
            screen.blit(done_title, (done_panel.x + 24, done_panel.y + 28))
            screen.blit(done_copy, (done_panel.x + 24, done_panel.y + 76))
            Setting._draw_vignette(screen, alpha=18)
            return

        lot = self.items[self.current]
        lot_rect = pygame.Rect(stage_rect.x + 24, stage_rect.y + 96, 560, 236)
        bidders_rect = pygame.Rect(lot_rect.right + 20, lot_rect.y, stage_rect.right - lot_rect.right - 44, 236)
        history_rect = pygame.Rect(stage_rect.x + 24, lot_rect.bottom + 18, stage_rect.w - 48, 150)
        footer_rect = pygame.Rect(stage_rect.x + 24, history_rect.bottom + 18, stage_rect.w - 48, 64)

        Setting._draw_vintage_card(screen, lot_rect, fill=palette["paper"], accent=palette["border"], radius=18)
        Setting._draw_vintage_card(screen, bidders_rect, fill=palette["paper_soft"], accent=palette["border_soft"], radius=18)
        Setting._draw_vintage_card(screen, history_rect, fill=palette["paper"], accent=palette["border_soft"], radius=18)
        Setting._draw_vintage_card(screen, footer_rect, fill=palette["panel"], accent=palette["border_soft"], radius=16)

        lot_badge = pygame.Rect(lot_rect.x + 18, lot_rect.y + 16, 118, 24)
        pygame.draw.rect(screen, palette["panel_deep"], lot_badge, border_radius=12)
        lot_badge_text = self.small_font.render("CURRENT LOT", True, (248, 241, 227))
        screen.blit(lot_badge_text, lot_badge_text.get_rect(center=lot_badge.center))

        lot_title = self.font.render(str(lot), True, palette["text"])
        screen.blit(lot_title, (lot_rect.x + 18, lot_rect.y + 50))

        artifact_data = getattr(self.museum_setup, "artifact_inventory", {}).get(lot, {})
        image_path = artifact_data.get("image_path", "") if isinstance(artifact_data, dict) else ""
        artifact_image = self.museum_setup.load_artifact_image(image_path) if hasattr(self.museum_setup, "load_artifact_image") else None
        image_panel = pygame.Rect(lot_rect.x + 20, lot_rect.y + 92, 172, 124)
        pygame.draw.rect(screen, palette["paper_soft"], image_panel, border_radius=14)
        pygame.draw.rect(screen, palette["border_soft"], image_panel, 1, border_radius=14)
        if artifact_image:
            scaled_image = pygame.transform.scale(artifact_image, (108, 108))
            screen.blit(scaled_image, scaled_image.get_rect(center=image_panel.center))
        else:
            fallback_text = self.small_font.render("No image", True, palette["muted"])
            screen.blit(fallback_text, fallback_text.get_rect(center=image_panel.center))

        price_box = pygame.Rect(lot_rect.right - 218, lot_rect.y + 18, 198, 88)
        pygame.draw.rect(screen, palette["panel_deep"], price_box, border_radius=16)
        pygame.draw.rect(screen, palette["gold"], price_box, 2, border_radius=16)
        price_label = self.small_font.render("TOP BID", True, (232, 214, 182))
        price_text = self.font.render(f"{int(self.bid)} G", True, (255, 244, 214))
        screen.blit(price_label, (price_box.x + 16, price_box.y + 12))
        screen.blit(price_text, price_text.get_rect(midright=(price_box.right - 16, price_box.centery + 10)))

        highest_bidder = self.highest_bidder or "None yet"
        time_left = max(0, self.duration - self.timer)
        lot_lines = [
            ("Lead bidder", highest_bidder),
            ("Time left", self._format_time(time_left)),
            ("Minimum next bid", f"{int(self.bid + self.min_increment)} G"),
        ]
        for idx, (label, value) in enumerate(lot_lines):
            Setting._draw_labeled_value(
                screen,
                self.small_font,
                self.small_font,
                label,
                value,
                pygame.Rect(lot_rect.x + 210, lot_rect.y + 118 + idx * 30, lot_rect.w - 232, 24),
                accent=palette["gold"],
            )

        bidders_title = self.small_font.render("Bidders", True, palette["text"])
        screen.blit(bidders_title, (bidders_rect.x + 16, bidders_rect.y + 16))
        for i, ai in enumerate(self.ai_bidders):
            row_rect = pygame.Rect(bidders_rect.x + 14, bidders_rect.y + 48 + i * 44, bidders_rect.w - 28, 34)
            pygame.draw.rect(screen, palette["paper"], row_rect, border_radius=12)
            pygame.draw.rect(screen, palette["border_soft"], row_rect, 1, border_radius=12)
            name_s = self.small_font.render(ai["name"], True, palette["text"])
            budget_s = self.small_font.render(f"{ai['budget']} G", True, palette["gold"])
            screen.blit(name_s, (row_rect.x + 12, row_rect.y + 7))
            screen.blit(budget_s, budget_s.get_rect(midright=(row_rect.right - 12, row_rect.centery)))

        history_title = self.small_font.render("Recent bids", True, palette["text"])
        screen.blit(history_title, (history_rect.x + 16, history_rect.y + 14))
        history_items = self.bid_history[:5] if self.bid_history else [("No bids yet", "", "")]
        for idx, (who, amount, at) in enumerate(history_items):
            line_y = history_rect.y + 46 + idx * 20
            if amount == "":
                line = self.small_font.render(str(who), True, palette["muted"])
            else:
                line = self.small_font.render(f"{who}  {amount} G  [{at}]", True, palette["text"])
            screen.blit(line, (history_rect.x + 18, line_y))

        footer_left = self.small_font.render("Enter a bid from the button above to join the auction.", True, palette["muted"])
        footer_right = self.small_font.render(f"Round timer  {max(0, (self.duration - self.timer) // 60)}s", True, palette["gold"])
        screen.blit(footer_left, (footer_rect.x + 16, footer_rect.y + 22))
        screen.blit(footer_right, footer_right.get_rect(midright=(footer_rect.right - 16, footer_rect.centery)))

        if self.input_active:
            input_w = 460
            input_h = 156
            input_x = (self.width - input_w) // 2
            input_y = (self.height - input_h) // 2
            modal_rect = pygame.Rect(input_x, input_y, input_w, input_h)
            Setting._draw_vintage_card(screen, modal_rect, fill=palette["paper"], accent=palette["gold"], radius=18)
            min_allowed = self.bid + self.min_increment
            player_money = max(0, getattr(self.museum_setup, "money", 0))
            prompt = self.small_font.render("Type your bid and press Enter.", True, palette["text"])
            helper = self.small_font.render(f"Allowed: {min_allowed} G to {player_money} G", True, palette["muted"])
            value_box = pygame.Rect(input_x + 18, input_y + 64, input_w - 36, 48)
            pygame.draw.rect(screen, palette["paper_soft"], value_box, border_radius=12)
            pygame.draw.rect(screen, palette["border"], value_box, 2, border_radius=12)
            display_text = self.font.render(self.input_text if self.input_text else "0", True, palette["text"])
            screen.blit(prompt, (input_x + 18, input_y + 18))
            screen.blit(helper, (input_x + 18, input_y + 38))
            screen.blit(display_text, (value_box.x + 14, value_box.y + 8))
            if self.input_error:
                error_text = self.small_font.render(self.input_error, True, palette["red"])
                screen.blit(error_text, (input_x + 18, input_y + 120))

        Setting._draw_vignette(screen, alpha=18)


class mainGame:
    def __init__(self):
        pygame.init()
        self.gameDisplay = pygame.display.set_mode((1280, 720))
        self.gameDisplayWidth = 1280
        self.gameDisplayHeight = 720
        pygame.display.set_caption("Main Game")

        self.NeoDunggeunmoProFont = NeoDunggeunmoProFont
        self.title_font = pygame.font.Font(self.NeoDunggeunmoProFont, 54)
        self.menu_font = pygame.font.Font(self.NeoDunggeunmoProFont, 28)
        self.receipt_font = pygame.font.Font(self.NeoDunggeunmoProFont, 28)
        self.receipt_small = pygame.font.Font(self.NeoDunggeunmoProFont, 18)
        self.save_path = os.path.join("assets", "data", "savegame.json")
        self.scene = "title"

        self.start_button = Setting.BorderButton(0, 0, 320, 78, "Start", self.menu_font, (42, 31, 20), "center", (248, 240, 226), (122, 88, 55), 3, (233, 219, 196))
        self.start_button.rect.center = (640, 430)
        self.continue_button = Setting.BorderButton(0, 0, 320, 78, "Continue", self.menu_font, (42, 31, 20), "center", (248, 240, 226), (122, 88, 55), 3, (233, 219, 196))
        self.continue_button.rect.center = (640, 528)

        self._clear_session_state()
        self._sync_save_state()

    def _clear_session_state(self):
        self.money = 2000
        self.trendy = 0
        self.time = 0
        self.current_day = 1
        self.dialogue_manager = None
        self.dialogue_ui = None
        self.museum_setup = None
        self.tutorial_action_baselines = {
            "add_room": 0,
            "install_artifact": 0,
            "return_artifact": 0,
        }
        self.tutorial_tracking_index = -1
        self.tutorialDone = False
        self.museum_setup_done = False
        self.entry_fee = 100
        self.entry_fee_input_active = False
        self.entry_fee_input_text = str(self.entry_fee)
        self.museum_operation = None
        self.operation_started = False
        self.show_receipt = False
        self.pending_receipt = None
        self.receipt_choice = False
        self.in_auction = False
        self.auction = None

    def _create_dialogue_manager(self):
        self.dialogue_manager = Setting.DialogueManager("assets/data/tutorialDialogue.csv")
        self.dialogue_manager.set_font(self.NeoDunggeunmoProFont)
        self.dialogue_ui = Setting.DialogueBox(100, 520, 1080, 160, npc_size=(320, 320))
        self.dialogue_ui.set_font(self.NeoDunggeunmoProFont)

    def _create_museum_setup(self, starting_money):
        self.museum_setup = Setting.MuseumSetup(
            self.gameDisplayWidth,
            self.gameDisplayHeight,
            self.NeoDunggeunmoProFont,
            self.NeoDunggeunmoProFont,
            starting_money=starting_money,
            room_cost=1000,
        )
        self.museum_setup.set_font(self.NeoDunggeunmoProFont, 20)

    def _reset_setup_progress(self):
        if not self.museum_setup:
            return

        self.museum_setup.money = 2000
        self.museum_setup.room_cost = 1000
        self.museum_setup.reputation = 1
        self.museum_setup.cumulative_wealth = 0
        self.museum_setup.cumulative_artifacts = 0
        self.museum_setup.artifact_inventory = self.museum_setup.default_artifact_inventory()
        self.museum_setup.save_artifact_inventory()

        for tab_idx, csv_path in self.museum_setup.customization_catalog_paths.items():
            defaults = self.museum_setup.default_customization_catalog(tab_idx)
            self.museum_setup.tab_items[tab_idx] = defaults
            self.museum_setup.save_customization_catalog(csv_path, defaults)

        self.museum_setup._update_artifact_palette()
        self.museum_setup._recalculate_permanent_appeal()

    def _sync_save_state(self):
        self.has_save = os.path.exists(self.save_path)
        self.save_preview = None
        if not self.has_save:
            return
        try:
            with open(self.save_path, "r", encoding="utf-8") as file:
                data = json.load(file)
            self.save_preview = {
                "day": int(data.get("current_day", 1)),
                "money": int(data.get("money", 0)),
            }
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            self.has_save = False
            self.save_preview = None

    def _build_session(self, saved_state=None):
        self._clear_session_state()
        self._create_dialogue_manager()

        starting_money = 2000
        if isinstance(saved_state, dict):
            starting_money = int(saved_state.get("money", starting_money))
        self._create_museum_setup(starting_money)

        if isinstance(saved_state, dict):
            self.money = int(saved_state.get("money", starting_money))
            self.trendy = int(saved_state.get("trendy", 0))
            self.time = int(saved_state.get("time", 0))
            self.current_day = max(1, int(saved_state.get("current_day", 1)))
            self.tutorialDone = bool(saved_state.get("tutorial_done", True))
            self.entry_fee = max(0, int(saved_state.get("entry_fee", 100)))
            self.entry_fee_input_text = str(self.entry_fee)
            self.museum_setup.import_state(saved_state.get("museum_setup", {}))
            self.money = self.museum_setup.money
            if self.tutorialDone:
                self.dialogue_manager.is_active = False
            else:
                self.dialogue_manager.start_dialogue()
        else:
            self._reset_setup_progress()
            self.money = self.museum_setup.money
            self.dialogue_manager.start_dialogue()

        self.scene = "game"

    def _delete_save_file(self):
        if os.path.exists(self.save_path):
            try:
                os.remove(self.save_path)
            except OSError:
                pass
        self._sync_save_state()

    def _save_game(self):
        if not self.museum_setup:
            return

        payload = {
            "current_day": int(self.current_day),
            "money": int(self.museum_setup.money),
            "trendy": int(self.trendy),
            "time": int(self.time),
            "tutorial_done": bool(self.tutorialDone),
            "entry_fee": int(self.entry_fee),
            "museum_setup": self.museum_setup.export_state(),
        }
        os.makedirs(os.path.dirname(self.save_path), exist_ok=True)
        with open(self.save_path, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)
        self._sync_save_state()

    def _load_game(self):
        if not os.path.exists(self.save_path):
            self._sync_save_state()
            return False
        try:
            with open(self.save_path, "r", encoding="utf-8") as file:
                saved_state = json.load(file)
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            self._sync_save_state()
            return False

        self._build_session(saved_state)
        self._sync_save_state()
        return True

    def _start_new_game(self):
        self._delete_save_file()
        self._build_session()

    def _handle_title_event(self, event):
        if self.start_button.is_clicked(event):
            self._start_new_game()
            return
        if self.has_save and self.continue_button.is_clicked(event):
            self._load_game()

    def _draw_title_screen(self):
        palette = Setting.VINTAGE_PALETTE
        Setting._draw_parchment_background(self.gameDisplay, self.gameDisplay.get_rect(), top_color=(236, 228, 214), bottom_color=(210, 190, 162))

        banner_rect = pygame.Rect(260, 120, 760, 190)
        Setting._draw_vintage_card(self.gameDisplay, banner_rect, fill=palette["paper"], accent=palette["border"], radius=24)
        title = self.title_font.render("Museum Curator", True, palette["text"])
        subtitle = self.menu_font.render("Build your gallery, open each day, and keep the collection growing.", True, palette["muted"])
        self.gameDisplay.blit(title, title.get_rect(center=(banner_rect.centerx, banner_rect.y + 70)))
        self.gameDisplay.blit(subtitle, subtitle.get_rect(center=(banner_rect.centerx, banner_rect.y + 128)))

        self.start_button.draw(self.gameDisplay)
        self.continue_button.draw(self.gameDisplay)

        if not self.has_save:
            disabled = pygame.Surface((self.continue_button.rect.width, self.continue_button.rect.height), pygame.SRCALPHA)
            disabled.fill((70, 55, 35, 130))
            self.gameDisplay.blit(disabled, self.continue_button.rect.topleft)
            label = self.receipt_small.render("No save data yet", True, (92, 72, 48))
            self.gameDisplay.blit(label, label.get_rect(center=(640, 620)))
        elif self.save_preview:
            preview_text = f"Day {self.save_preview['day']}  |  Funds {self.save_preview['money']} G"
            label = self.receipt_small.render(preview_text, True, palette["muted"])
            self.gameDisplay.blit(label, label.get_rect(center=(640, 620)))

        Setting._draw_vignette(self.gameDisplay, alpha=22)

    def get_current_tutorial_row(self):
        return self.dialogue_manager.get_current_row()

    def installed_artifact_count(self):
        return sum(1 for room in self.museum_setup.rooms if room.artifact is not None)

    def sync_action_baseline(self, row):
        advance_value = row.get("advance_value", "")
        if advance_value == "add_room":
            self.tutorial_action_baselines["add_room"] = len(self.museum_setup.rooms)
        elif advance_value in ("install_artifact", "return_artifact"):
            self.tutorial_action_baselines[advance_value] = self.installed_artifact_count()

    def is_action_step_complete(self, row):
        advance_value = row.get("advance_value", "")
        if advance_value == "add_room":
            return len(self.museum_setup.rooms) > self.tutorial_action_baselines["add_room"]
        if advance_value == "install_artifact":
            return self.installed_artifact_count() > self.tutorial_action_baselines["install_artifact"]
        if advance_value == "return_artifact":
            return self.installed_artifact_count() < self.tutorial_action_baselines["return_artifact"]
        return False

    def is_design_mode(self):
        return self.tutorialDone and not self.operation_started and not self.in_auction

    def _get_receipt_rects(self):
        box_w = 540
        box_h = 360
        box_x = (self.gameDisplayWidth - box_w) // 2
        box_y = 140
        button_y = box_y + box_h + 24
        auction_rect = pygame.Rect(box_x + 20, button_y, 240, 50)
        design_rect = pygame.Rect(box_x + box_w - 260, button_y, 240, 50)
        return box_x, box_y, box_w, box_h, auction_rect, design_rect

    def _get_entry_fee_rect(self):
        return pygame.Rect(32, 28, 320, 64)

    def _reset_receipt_state(self):
        self.show_receipt = False
        self.pending_receipt = None
        self.receipt_choice = False

    def _return_to_design_mode(self, money=None):
        if money is not None:
            self.museum_setup.money = money
            self.money = money
        self.operation_started = False
        self.museum_operation = None
        self.museum_setup_done = False
        self.in_auction = False
        self.auction = None
        self._reset_receipt_state()
        if self.scene == "game" and self.museum_setup:
            self._save_game()

    def _start_operation_mode(self):
        self.museum_operation = Operation.MuseumOperation(
            self.gameDisplayWidth,
            self.gameDisplayHeight,
            self.NeoDunggeunmoProFont,
            self.NeoDunggeunmoProFont,
            self.museum_setup,
            starting_money=self.museum_setup.money,
            entry_fee=self.entry_fee,
            day=self.current_day,
        )
        self.operation_started = True
        self.museum_setup_done = False
        return True

    def _start_auction_mode(self):
        op = self.pending_receipt
        updated_money = getattr(op, "money", self.museum_setup.money) if op else self.museum_setup.money
        items = [room.artifact for room in self.museum_setup.rooms if getattr(room, "artifact", None)]
        if not items:
            print("[DEBUG] No artifacts to auction. Returning to design mode.")
            self._return_to_design_mode(updated_money)
            return

        self.museum_setup.money = updated_money
        self.money = updated_money
        self._reset_receipt_state()
        self.operation_started = False
        self.museum_operation = None
        self.museum_setup_done = False
        self.auction = Auction(
            self.museum_setup,
            self.gameDisplayWidth,
            self.gameDisplayHeight,
            self.NeoDunggeunmoProFont,
            self.NeoDunggeunmoProFont,
        )
        self.in_auction = True

    def _handle_entry_fee_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            fee_rect = self._get_entry_fee_rect()
            if fee_rect.collidepoint(event.pos):
                self.entry_fee_input_active = True
                self.entry_fee_input_text = ""
            elif self.entry_fee_input_active:
                self.entry_fee_input_active = False
                self.entry_fee_input_text = str(self.entry_fee)

        if not self.entry_fee_input_active or event.type != pygame.KEYDOWN:
            return

        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            try:
                value = int(self.entry_fee_input_text) if self.entry_fee_input_text else 0
            except ValueError:
                value = 0
            self.entry_fee = max(0, value)
            self.entry_fee_input_active = False
            self.entry_fee_input_text = str(self.entry_fee)
        elif event.key == pygame.K_ESCAPE:
            self.entry_fee_input_active = False
            self.entry_fee_input_text = str(self.entry_fee)
        elif event.key == pygame.K_BACKSPACE:
            self.entry_fee_input_text = self.entry_fee_input_text[:-1]
        elif event.unicode.isdigit() and len(self.entry_fee_input_text) < 7:
            self.entry_fee_input_text += event.unicode

    def _handle_receipt_event(self, event):
        if not self.show_receipt:
            return False
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return True

        _, _, _, _, auction_rect, design_rect = self._get_receipt_rects()
        if auction_rect.collidepoint(event.pos):
            print("[DEBUG] auction_rect clicked")
            self.receipt_choice = True
            self._start_auction_mode()
        elif design_rect.collidepoint(event.pos):
            self.receipt_choice = True
            op = self.pending_receipt
            updated_money = getattr(op, "money", self.museum_setup.money) if op else self.museum_setup.money
            self._return_to_design_mode(updated_money)
        elif not self.receipt_choice:
            self.receipt_choice = True
            print(f"[DEBUG] receipt clicked: showing choices (event.pos={event.pos})")
        return True

    def _handle_space_advance(self, event):
        if event.type != pygame.KEYDOWN or event.key != pygame.K_SPACE:
            return

        current_row = self.get_current_tutorial_row()
        current_advance_type = current_row.get("advance_type", "space") if current_row else "space"
        if self.dialogue_manager.is_active:
            if self.dialogue_ui.advance_page():
                return
            if current_advance_type == "space":
                self.dialogue_manager.next_line()
                if not self.dialogue_manager.is_active:
                    self.tutorialDone = True
        elif not self.tutorialDone:
            self.tutorialDone = True

    def _handle_event(self, event):
        if self.scene == "title":
            self._handle_title_event(event)
            return

        current_row = self.get_current_tutorial_row()
        current_advance_type = current_row.get("advance_type", "space") if current_row else "space"

        if self.dialogue_manager.is_active and current_advance_type == "action":
            self.museum_setup.handle_event(event)

        if self.is_design_mode():
            self.museum_setup.handle_event(event)
            self._handle_entry_fee_event(event)

        if self.operation_started and self.museum_operation:
            self.museum_operation.handle_event(event)

        if self.in_auction and self.auction:
            self.auction.handle_event(event)

        if self._handle_receipt_event(event):
            return

        self._handle_space_advance(event)

    def _update_tutorial(self):
        if self.scene != "game":
            return
        if not self.dialogue_manager.is_active:
            return

        current_row = self.get_current_tutorial_row()
        if current_row is None:
            return

        if self.tutorial_tracking_index != self.dialogue_manager.current_index:
            self.tutorial_tracking_index = self.dialogue_manager.current_index
            if current_row.get("advance_type", "space") == "action":
                self.sync_action_baseline(current_row)

        if current_row.get("advance_type", "space") == "action":
            self.museum_setup.update()
            self.money = self.museum_setup.money
            if self.is_action_step_complete(current_row):
                self.dialogue_manager.next_line()
                if not self.dialogue_manager.is_active:
                    self.tutorialDone = True

    def _update_design_mode(self):
        if self.scene != "game":
            return
        if not self.is_design_mode():
            return

        self.museum_setup.update()
        self.money = self.museum_setup.money
        if self.museum_setup.next_day_button_clicked:
            self.museum_setup.next_day_button_clicked = False
            self.museum_setup_done = True
            print("[DEBUG] Museum setup completed! Starting operation mode.")
            self._start_operation_mode()

    def _update_operation_mode(self):
        if self.scene != "game":
            return
        if not (self.operation_started and self.museum_operation):
            return

        self.museum_operation.update()
        if self.museum_operation.day_end_button_clicked:
            print(f"[DEBUG] Day {self.museum_operation.day} ended! Money: {self.museum_operation.money}")
            self.museum_operation.get_day_summary()
            print(
                f"[DEBUG] Reputation: {self.museum_setup.reputation} | "
                f"Cumulative wealth: {self.museum_setup.cumulative_wealth}"
            )
            self.pending_receipt = self.museum_operation
            self.show_receipt = True
            self.receipt_choice = True
            self.current_day = max(self.current_day + 1, self.museum_operation.day + 1)
            self.money = self.museum_operation.money
            self.museum_setup.money = self.museum_operation.money
            self._save_game()
            self.museum_operation.day_end_button_clicked = False

    def _update_auction_mode(self):
        if self.scene != "game":
            return
        if not (self.in_auction and self.auction):
            return

        self.auction.update()
        if self.auction.done:
            self._return_to_design_mode(self.museum_setup.money)

    def _draw_receipt_overlay(self):
        if not (self.show_receipt and self.pending_receipt):
            return

        op = self.pending_receipt
        start = getattr(op, "starting_money", 0)
        end = getattr(op, "money", 0)
        earned = max(0, end - start)
        lost = max(0, start - end)
        box_x, box_y, box_w, box_h, auction_rect, design_rect = self._get_receipt_rects()

        overlay = pygame.Surface((self.gameDisplayWidth, self.gameDisplayHeight), pygame.SRCALPHA)
        overlay.fill((22, 18, 16, 150))
        self.gameDisplay.blit(overlay, (0, 0))
        pygame.draw.rect(self.gameDisplay, (0, 0, 0, 80), (box_x + 6, box_y + 8, box_w, box_h), border_radius=18)
        pygame.draw.rect(self.gameDisplay, (248, 242, 232), (box_x, box_y, box_w, box_h), border_radius=18)
        pygame.draw.rect(self.gameDisplay, (122, 88, 55), (box_x, box_y, box_w, box_h), 3, border_radius=18)
        for i in range(8):
            y = box_y + 42 + i * 32
            pygame.draw.line(self.gameDisplay, (235, 230, 220), (box_x + 24, y), (box_x + box_w - 24, y), 1)

        title_surf = self.receipt_font.render("영수증", True, (40, 30, 20))
        title_shadow = self.receipt_font.render("영수증", True, (255, 255, 255))
        self.gameDisplay.blit(title_shadow, (box_x + 26, box_y + 18))
        self.gameDisplay.blit(title_surf, (box_x + 25, box_y + 17))
        subtitle = self.receipt_small.render("일일 정산서", True, (110, 85, 55))
        self.gameDisplay.blit(subtitle, (box_x + 28, box_y + 60))

        lines = [
            f"시작 자금: {start}원",
            f"벌어들인 금액: {earned}원",
            f"잃은 금액: {lost}원",
            f"합계(현재 자금): {end}원",
        ]
        for i, line in enumerate(lines):
            color = (30, 30, 30) if i < 3 else (170, 120, 35)
            surf = self.receipt_small.render(line, True, color)
            self.gameDisplay.blit(surf, (box_x + 40, box_y + 98 + i * 46))

        total_box = pygame.Rect(box_x + 28, box_y + 260, box_w - 56, 60)
        pygame.draw.rect(self.gameDisplay, (241, 230, 211), total_box, border_radius=12)
        pygame.draw.rect(self.gameDisplay, (190, 141, 76), total_box, 2, border_radius=12)
        total_label = self.receipt_small.render("최종 자금", True, (110, 85, 55))
        total_value = self.receipt_font.render(f"{end}원", True, (176, 120, 35))
        self.gameDisplay.blit(total_label, (total_box.x + 16, total_box.y + 8))
        self.gameDisplay.blit(total_value, total_value.get_rect(midright=(total_box.right - 16, total_box.centery)))

        hint_text = "버튼을 선택해 다음 단계를 진행하세요." if self.receipt_choice else "화면을 클릭해 다음 선택지를 여세요."
        hint = self.receipt_small.render(hint_text, True, (90, 90, 90))
        self.gameDisplay.blit(hint, (box_x + 36, box_y + box_h - 34))

        if self.receipt_choice:
            pygame.draw.rect(self.gameDisplay, (220, 200, 150), auction_rect, border_radius=8)
            pygame.draw.rect(self.gameDisplay, (200, 170, 90), auction_rect, 3, border_radius=8)
            pygame.draw.rect(self.gameDisplay, (220, 200, 150), design_rect, border_radius=8)
            pygame.draw.rect(self.gameDisplay, (200, 170, 90), design_rect, 3, border_radius=8)
            auction_text = self.receipt_small.render("경매 모드로 이동", True, (30, 30, 30))
            design_text = self.receipt_small.render("설계 모드로 복귀", True, (30, 30, 30))
            self.gameDisplay.blit(auction_text, auction_text.get_rect(center=auction_rect.center))
            self.gameDisplay.blit(design_text, design_text.get_rect(center=design_rect.center))

    def _draw_design_hud(self):
        fee_box = pygame.Rect(32, 28, 280, 56)
        pygame.draw.rect(self.gameDisplay, (248, 242, 232), fee_box, border_radius=14)
        pygame.draw.rect(self.gameDisplay, (122, 88, 55), fee_box, 3, border_radius=14)
        fee_label = self.receipt_small.render(f"입장료 {self.entry_fee}원", True, (60, 50, 30))
        self.gameDisplay.blit(fee_label, fee_label.get_rect(center=fee_box.center))
        help_text = self.receipt_small.render("클릭 후 숫자 입력, Enter로 확정", True, (90, 90, 90))
        self.gameDisplay.blit(help_text, (40, 94))
        if not self.entry_fee_input_active:
            return

        input_w = 260
        input_h = 54
        input_x = 40
        input_y = 128
        pygame.draw.rect(self.gameDisplay, (25, 25, 28), (input_x - 4, input_y - 4, input_w + 8, input_h + 8), border_radius=14)
        pygame.draw.rect(self.gameDisplay, (252, 248, 240), (input_x, input_y, input_w, input_h), border_radius=14)
        prompt = self.receipt_small.render("새 입장료 입력", True, (80, 60, 30))
        self.gameDisplay.blit(prompt, (input_x + 10, input_y + 6))
        value_text = self.receipt_font.render(self.entry_fee_input_text if self.entry_fee_input_text else "", True, (30, 30, 30))
        self.gameDisplay.blit(value_text, (input_x + 10, input_y + 20))

    def _draw_transition_screen(self):
        self.gameDisplay.fill((220, 232, 245))
        overlay = pygame.Surface((self.gameDisplayWidth, self.gameDisplayHeight), pygame.SRCALPHA)
        for y in range(self.gameDisplayHeight):
            t = y / max(1, self.gameDisplayHeight)
            color = (
                int(220 + (190 - 220) * t),
                int(232 + (220 - 232) * t),
                int(245 + (248 - 245) * t),
            )
            pygame.draw.line(overlay, color, (0, y), (self.gameDisplayWidth, y))
        for cx, cy, scale in [(140, 70, 1.0), (350, 54, 0.86), (620, 82, 1.1), (890, 62, 0.92)]:
            for ox, oy, r in [(-24, 4, 18), (-4, -7, 24), (18, 2, 20), (38, 6, 15)]:
                pygame.draw.circle(overlay, (255, 255, 255, 100), (int(cx + ox * scale), int(cy + oy * scale)), int(r * scale))
            pygame.draw.ellipse(overlay, (255, 255, 255, 100), pygame.Rect(int(cx - 40 * scale), int(cy - 10 * scale), int(84 * scale), int(32 * scale)))
        pygame.draw.circle(overlay, (255, 238, 190, 220), (1040, 92), 30)
        self.gameDisplay.blit(overlay, (0, 0))
        transition_text = Setting.Text(640, 360, 40, "다음 날로 이동 중..", self.NeoDunggeunmoProFont, (0, 0, 0), "center", True)
        transition_text.draw(self.gameDisplay)

    def _draw_frame(self):
        if self.scene == "title":
            self._draw_title_screen()
            return

        if self.dialogue_manager.is_active:
            current_row = self.get_current_tutorial_row()
            if current_row is not None and current_row.get("advance_type", "space") == "action":
                self.museum_setup.draw(self.gameDisplay)
            else:
                self.gameDisplay.fill((255, 255, 255))
            current_data = self.dialogue_manager.get_current_data()
            if current_data:
                self.dialogue_ui.draw(
                    self.gameDisplay,
                    current_data["text"],
                    npc_image=current_data["image"],
                    font=current_data.get("font"),
                )
        elif self.operation_started and self.museum_operation:
            self.museum_operation.draw(self.gameDisplay)
            self._draw_receipt_overlay()
        elif self.is_design_mode():
            self.museum_setup.draw(self.gameDisplay)
            self._draw_design_hud()
        elif self.museum_setup_done:
            self._draw_transition_screen()
        else:
            msg = Setting.Text(640, 360, 40, "스페이스를 눌러 설계 모드로 이동", self.NeoDunggeunmoProFont, (0, 0, 0), "center", True)
            msg.draw(self.gameDisplay)

        if self.in_auction and self.auction:
            self.auction.draw(self.gameDisplay)

    def run(self):
        clock = pygame.time.Clock()

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                self._handle_event(event)

            self._update_tutorial()
            self._update_design_mode()
            self._update_operation_mode()
            self._update_auction_mode()
            self._draw_frame()

            pygame.display.update()
            clock.tick(60)


    def _draw_receipt_overlay(self):
        if not (self.show_receipt and self.pending_receipt):
            return

        palette = Setting.VINTAGE_PALETTE
        op = self.pending_receipt
        start = getattr(op, "starting_money", 0)
        end = getattr(op, "money", 0)
        earned = max(0, end - start)
        lost = max(0, start - end)
        box_x, box_y, box_w, box_h, auction_rect, design_rect = self._get_receipt_rects()
        card_rect = pygame.Rect(box_x, box_y, box_w, box_h)

        overlay = pygame.Surface((self.gameDisplayWidth, self.gameDisplayHeight), pygame.SRCALPHA)
        overlay.fill((18, 14, 12, 158))
        self.gameDisplay.blit(overlay, (0, 0))
        Setting._draw_vintage_card(self.gameDisplay, card_rect, fill=palette["paper"], accent=palette["border"], radius=20)

        badge_rect = pygame.Rect(card_rect.x + 26, card_rect.y + 20, 132, 24)
        pygame.draw.rect(self.gameDisplay, palette["panel_deep"], badge_rect, border_radius=12)
        badge_text = self.receipt_small.render("DAY SUMMARY", True, (248, 241, 227))
        self.gameDisplay.blit(badge_text, badge_text.get_rect(center=badge_rect.center))

        title = self.receipt_font.render("Ledger", True, palette["text"])
        subtitle = self.receipt_small.render("Today's operating result.", True, palette["muted"])
        self.gameDisplay.blit(title, (card_rect.x + 26, card_rect.y + 54))
        self.gameDisplay.blit(subtitle, (card_rect.x + 28, card_rect.y + 94))

        labels = [
            ("Opening funds", f"{start} G"),
            ("Income", f"{earned} G"),
            ("Loss", f"{lost} G"),
            ("Closing funds", f"{end} G"),
        ]
        for idx, (label, value) in enumerate(labels):
            Setting._draw_labeled_value(
                self.gameDisplay,
                self.receipt_small,
                self.receipt_small,
                label,
                value,
                pygame.Rect(card_rect.x + 30, card_rect.y + 132 + idx * 38, card_rect.w - 60, 28),
                accent=palette["gold"],
            )

        total_box = pygame.Rect(card_rect.x + 28, card_rect.y + 292, card_rect.w - 56, 56)
        pygame.draw.rect(self.gameDisplay, palette["paper_soft"], total_box, border_radius=14)
        pygame.draw.rect(self.gameDisplay, palette["gold"], total_box, 2, border_radius=14)
        total_label = self.receipt_small.render("Museum balance", True, palette["muted"])
        total_value = self.receipt_font.render(f"{end} G", True, palette["gold"])
        self.gameDisplay.blit(total_label, (total_box.x + 16, total_box.y + 8))
        self.gameDisplay.blit(total_value, total_value.get_rect(midright=(total_box.right - 16, total_box.centery + 2)))

        hint_text = "Choose the next step." if self.receipt_choice else "Click once to continue."
        hint = self.receipt_small.render(hint_text, True, palette["muted"])
        self.gameDisplay.blit(hint, (card_rect.x + 30, card_rect.bottom - 26))

        if self.receipt_choice:
            for rect, label in ((auction_rect, "Go To Auction"), (design_rect, "Back To Design")):
                pygame.draw.rect(self.gameDisplay, palette["gold"], rect, border_radius=12)
                pygame.draw.rect(self.gameDisplay, palette["border"], rect, 2, border_radius=12)
                text = self.receipt_small.render(label, True, palette["text"])
                self.gameDisplay.blit(text, text.get_rect(center=rect.center))

    def _draw_design_hud(self):
        palette = Setting.VINTAGE_PALETTE
        day_label = self.receipt_small.render(f"Day {self.current_day}", True, palette["text"])
        self.gameDisplay.blit(day_label, (40, 18))
        fee_box = self._get_entry_fee_rect()
        Setting._draw_vintage_card(self.gameDisplay, fee_box, fill=palette["paper"], accent=palette["border"], radius=16)
        label = self.receipt_small.render("Admission", True, palette["muted"])
        value = self.receipt_font.render(f"{self.entry_fee} G", True, palette["gold"])
        self.gameDisplay.blit(label, (fee_box.x + 16, fee_box.y + 10))
        self.gameDisplay.blit(value, value.get_rect(midright=(fee_box.right - 16, fee_box.centery + 8)))

        help_text = self.receipt_small.render("Click the admission card to edit the ticket price.", True, palette["muted"])
        self.gameDisplay.blit(help_text, (40, 102))
        if not self.entry_fee_input_active:
            return

        input_rect = pygame.Rect(40, 130, 292, 64)
        Setting._draw_vintage_card(self.gameDisplay, input_rect, fill=palette["paper_soft"], accent=palette["gold"], radius=16)
        prompt = self.receipt_small.render("New ticket price", True, palette["text"])
        value_text = self.receipt_font.render(self.entry_fee_input_text if self.entry_fee_input_text else "0", True, palette["text"])
        self.gameDisplay.blit(prompt, (input_rect.x + 14, input_rect.y + 8))
        self.gameDisplay.blit(value_text, (input_rect.x + 14, input_rect.y + 26))

    def _draw_transition_screen(self):
        palette = Setting.VINTAGE_PALETTE
        Setting._draw_parchment_background(self.gameDisplay, self.gameDisplay.get_rect(), top_color=(230, 240, 236), bottom_color=palette["bg_bottom"])
        cloud_layer = pygame.Surface((self.gameDisplayWidth, self.gameDisplayHeight), pygame.SRCALPHA)
        for cx, cy, scale in [(160, 94, 1.0), (360, 74, 0.9), (620, 112, 1.08), (930, 86, 0.95)]:
            for ox, oy, r in [(-28, 8, 18), (-6, -7, 24), (20, 3, 20), (42, 8, 14)]:
                pygame.draw.circle(cloud_layer, (255, 255, 255, 110), (int(cx + ox * scale), int(cy + oy * scale)), int(r * scale))
            pygame.draw.ellipse(cloud_layer, (255, 255, 255, 100), pygame.Rect(int(cx - 40 * scale), int(cy - 10 * scale), int(86 * scale), int(34 * scale)))
        self.gameDisplay.blit(cloud_layer, (0, 0))

        card_rect = pygame.Rect(370, 230, 540, 170)
        Setting._draw_vintage_card(self.gameDisplay, card_rect, fill=palette["paper"], accent=palette["border"], radius=22)
        badge_rect = pygame.Rect(card_rect.x + 22, card_rect.y + 18, 128, 24)
        pygame.draw.rect(self.gameDisplay, palette["panel_deep"], badge_rect, border_radius=12)
        badge = self.receipt_small.render("NEXT DAY", True, (248, 241, 227))
        self.gameDisplay.blit(badge, badge.get_rect(center=badge_rect.center))

        title = Setting.Text(card_rect.centerx, card_rect.y + 78, 38, "Opening The Museum", self.NeoDunggeunmoProFont, palette["text"], "center", True)
        subtitle = Setting.Text(card_rect.centerx, card_rect.y + 118, 20, "Visitors are arriving for a new day.", self.NeoDunggeunmoProFont, palette["muted"], "center", True)
        title.draw(self.gameDisplay)
        subtitle.draw(self.gameDisplay)
        Setting._draw_vignette(self.gameDisplay, alpha=18)

    def _draw_frame(self):
        if self.scene == "title":
            self._draw_title_screen()
            return

        if self.dialogue_manager.is_active:
            current_row = self.get_current_tutorial_row()
            if current_row is not None and current_row.get("advance_type", "space") == "action":
                self.museum_setup.draw(self.gameDisplay)
            else:
                Setting._draw_parchment_background(self.gameDisplay, self.gameDisplay.get_rect())
            current_data = self.dialogue_manager.get_current_data()
            if current_data:
                self.dialogue_ui.draw(
                    self.gameDisplay,
                    current_data["text"],
                    npc_image=current_data["image"],
                    font=current_data.get("font"),
                )
        elif self.operation_started and self.museum_operation:
            self.museum_operation.draw(self.gameDisplay)
            self._draw_receipt_overlay()
        elif self.is_design_mode():
            self.museum_setup.draw(self.gameDisplay)
            self._draw_design_hud()
        elif self.museum_setup_done:
            self._draw_transition_screen()
        else:
            Setting._draw_parchment_background(self.gameDisplay, self.gameDisplay.get_rect())
            card_rect = pygame.Rect(320, 250, 640, 160)
            Setting._draw_vintage_card(self.gameDisplay, card_rect, fill=Setting.VINTAGE_PALETTE["paper"], accent=Setting.VINTAGE_PALETTE["border"], radius=22)
            title = Setting.Text(640, 302, 34, "Ready For Curation", self.NeoDunggeunmoProFont, Setting.VINTAGE_PALETTE["text"], "center", True)
            subtitle = Setting.Text(640, 346, 20, "Press Space to enter the museum design floor.", self.NeoDunggeunmoProFont, Setting.VINTAGE_PALETTE["muted"], "center", True)
            title.draw(self.gameDisplay)
            subtitle.draw(self.gameDisplay)

        if self.in_auction and self.auction:
            self.auction.draw(self.gameDisplay)

if __name__ == "__main__":
    mainGame().run()
