import pygame
import sys

DIFF_LABELS = {
    "easy":   "easy",
    "medium": "medium",
    "hard":   "imposible",
}

class Menu:
    def __init__(self, screen, font, width, height):
        self.screen = screen
        self.font = font
        self.small_font = pygame.font.SysFont("Arial", 22, bold=True)
        self.width = width
        self.height = height
        self.difficulty = "medium"       # поточна складність
        self.show_diff_panel = False     # чи розгорнута панель вибору

        try:
            self.bg = pygame.image.load("menu_bg.png").convert_alpha()
            self.bg = pygame.transform.scale(self.bg, (self.width, self.height))
        except:
            print("Попередження: Файл menu_bg.png не знайдено!")
            self.bg = None

    # ------------------------------------------------------------------ #
    def draw(self):
        self.screen.fill((0, 0, 0))
        if self.bg:
            self.screen.blit(self.bg, (0, 0))

        btn_w, btn_h = 260, 60
        btn_x = self.width // 2 - btn_w // 2

        # ---- Кнопка ГРАТИ (помаранчева) ----
        btn_start = pygame.draw.rect(
            self.screen, (255, 140, 0),
            (btn_x, 240, btn_w, btn_h), border_radius=15)
        s_txt = self.font.render("ГРАТИ", True, (255, 255, 255))
        self.screen.blit(s_txt, (
            self.width // 2 - s_txt.get_width() // 2,
            240 + btn_h // 2 - s_txt.get_height() // 2))

        # ---- Кнопка РІВЕНЬ РИЗИКУ (фіолетова) ----
        diff_label = f"РІВЕНЬ СКЛАДНОСТІ: {DIFF_LABELS[self.difficulty]}"
        btn_diff = pygame.draw.rect(
            self.screen, (80, 0, 160),
            (btn_x, 320, btn_w, btn_h), border_radius=15)
        d_txt = self.small_font.render(diff_label, True, (255, 255, 255))
        self.screen.blit(d_txt, (
            self.width // 2 - d_txt.get_width() // 2,
            320 + btn_h // 2 - d_txt.get_height() // 2))

        # ---- Підменю вибору складності ----
        sub_btns = {}
        if self.show_diff_panel:
            colors = {
                "easy":   (0,  180,  60),
                "medium": (200, 160,   0),
                "hard":   (200,  30,  30),
            }
            sub_w, sub_h = 200, 46
            sub_x = self.width // 2 - sub_w // 2
            for i, key in enumerate(["easy", "medium", "hard"]):
                sy = 392 + i * (sub_h + 6)
                r = pygame.draw.rect(self.screen, colors[key],
                                     (sub_x, sy, sub_w, sub_h), border_radius=12)
                # Виділення поточного вибору
                if self.difficulty == key:
                    pygame.draw.rect(self.screen, (255, 255, 0),
                                     (sub_x, sy, sub_w, sub_h), 3, border_radius=12)
                lbl = self.small_font.render(DIFF_LABELS[key], True, (255, 255, 255))
                self.screen.blit(lbl, (
                    self.width // 2 - lbl.get_width() // 2,
                    sy + sub_h // 2 - lbl.get_height() // 2))
                sub_btns[key] = r

        return btn_start, btn_diff, sub_btns

    # ------------------------------------------------------------------ #
    def check_click(self, pos, btn_start, btn_diff, sub_btns):
        if btn_start.collidepoint(pos):
            self.show_diff_panel = False
            return "GAME"
        if btn_diff.collidepoint(pos):
            self.show_diff_panel = not self.show_diff_panel
            return "MENU"
        for key, r in sub_btns.items():
            if r.collidepoint(pos):
                self.difficulty = key
                self.show_diff_panel = False
                return "MENU"
        return "MENU"
