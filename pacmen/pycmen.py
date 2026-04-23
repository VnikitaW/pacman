import pygame
import sys
import random
from collections import deque
from PIL import Image
from menu import Menu

# ── Базові константи ─────────────────────────────────────────────────────────
TILE_SIZE = 40
WIDTH, HEIGHT = 25 * TILE_SIZE, 21 * TILE_SIZE
FPS = 60
GHOST_SCARED_DURATION = 8000   # мс
PACMAN_SPEED = 2               # швидкість гравця (пікс/кадр)

# ── Налаштування за складністю ────────────────────────────────────────────────
# ghost_count  – кількість привидів
# ghost_speed  – швидкість нормального руху (пікселів за кадр)
# bonus_min/max – інтервал спавну бонусу у мс
# chase_chance – ймовірність того, що привид переслідує гравця (а не йде рандом)
DIFFICULTY = {
    "easy": {
        "ghost_count": 3,
        "ghost_speed": 1,
        "scared_speed": 1,
        "bonus_min": 8_000,
        "bonus_max": 15_000,
        "chase_chance": 0.50,
    },
    "medium": {
        "ghost_count": 6,
        "ghost_speed": 2,
        "scared_speed": 1,
        "bonus_min": 15_000,
        "bonus_max": 30_000,
        "chase_chance": 0.70,
    },
    "hard": {
        "ghost_count": 9,
        "ghost_speed": 4,
        "scared_speed": 2,
        "bonus_min": 25_000,
        "bonus_max": 50_000,
        "chase_chance": 0.95,
    },
}

# Усі можливі точки спавну привидів
ALL_SPAWN_PTS = [
    (1,1),(23,1),(1,19),(23,19),
    (5,10),(19,10),(12,1),(12,19),
    (1,10),(23,10),
]

# ── Карта ─────────────────────────────────────────────────────────────────────
MAZE = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,1,1,1,0,1,1,1,1,1,0,1,0,1,1,1,1,1,0,1,1,1,0,1],
    [1,0,1,1,1,0,1,1,1,1,1,0,1,0,1,1,1,1,1,0,1,1,1,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,1,1,1,0,1,0,1,1,1,1,1,1,1,1,1,0,1,0,1,1,1,0,1],
    [1,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,1],
    [1,1,1,1,1,0,1,1,1,1,1,2,1,2,1,1,1,1,1,0,1,1,1,1,1],
    [2,2,2,2,1,0,1,2,2,2,2,2,2,2,2,2,2,2,1,0,1,2,2,2,2],
    [1,1,1,1,1,0,1,2,1,1,1,2,2,2,1,1,1,2,1,0,1,1,1,1,1],
    [0,0,0,0,0,0,2,2,1,2,2,2,2,2,2,2,1,2,2,0,0,0,0,0,0],
    [1,1,1,1,1,0,1,2,1,1,1,1,1,1,1,1,1,2,1,0,1,1,1,1,1],
    [2,2,2,2,1,0,1,2,2,2,2,2,2,2,2,2,2,2,1,0,1,2,2,2,2],
    [1,1,1,1,1,0,1,2,1,1,1,1,1,1,1,1,1,2,1,0,1,1,1,1,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,1,1,1,0,1,1,1,1,1,0,1,0,1,1,1,1,1,0,1,1,1,0,1],
    [1,0,0,0,1,0,0,0,0,0,0,0,2,0,0,0,0,0,0,0,1,0,0,0,1],
    [1,1,0,1,1,0,1,0,1,1,1,1,1,1,1,1,1,0,1,0,1,1,0,1,1],
    [1,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,1],
    [1,0,1,1,1,1,1,1,1,1,1,0,1,0,1,1,1,1,1,1,1,1,1,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

# ── Допоміжні функції ─────────────────────────────────────────────────────────
def get_passable_tiles(maze):
    return [(c, r) for r in range(len(maze)) for c in range(len(maze[0])) if maze[r][c] == 0]

def load_gif_frames(filename):
    try:
        pil_img = Image.open(filename)
        frames = []
        for i in range(pil_img.n_frames):
            pil_img.seek(i)
            frame = pil_img.convert('RGBA')
            py_img = pygame.image.fromstring(frame.tobytes(), frame.size, frame.mode)
            py_img = pygame.transform.scale(py_img, (TILE_SIZE, TILE_SIZE))
            frames.append(py_img)
        return frames
    except:
        s = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        s.fill((255, 0, 0))
        return [s]

def tile_of(rect):
    """Повертає (col, row) тайлу за центром rect."""
    return rect.centerx // TILE_SIZE, rect.centery // TILE_SIZE

def bfs_next_dir(maze, start_tile, target_tile):
    """
    BFS по тайлах лабіринту.
    Повертає напрямок (dx, dy) першого кроку від start до target,
    або None якщо шлях не знайдено.
    Прохідними вважаються тайли != 1 (0 та 2).
    """
    rows, cols = len(maze), len(maze[0])
    sx, sy = start_tile
    tx, ty = target_tile
    if (sx, sy) == (tx, ty):
        return None

    visited = {(sx, sy)}
    # queue: (col, row, first_direction)
    queue = deque()
    for d in [(1,0),(-1,0),(0,1),(0,-1)]:
        nx, ny = sx + d[0], sy + d[1]
        # Портал: якщо вийшли за межі по горизонталі — телепортуємось
        nx_w = nx % cols
        if maze[ny % rows][nx_w] != 1 and (nx_w, ny) not in visited:
            visited.add((nx_w, ny))
            queue.append((nx_w, ny, d))

    while queue:
        cx, cy, first_d = queue.popleft()
        if cx == tx and cy == ty:
            return first_d
        for d in [(1,0),(-1,0),(0,1),(0,-1)]:
            nx, ny = cx + d[0], cy + d[1]
            nx_w = nx % cols
            ny_c = ny % rows
            if maze[ny_c][nx_w] != 1 and (nx_w, ny_c) not in visited:
                visited.add((nx_w, ny_c))
                queue.append((nx_w, ny_c, first_d))
    return None

# ── Класи ─────────────────────────────────────────────────────────────────────
class Entity:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
        self.dir = (0, 0)
        self.next_dir = (0, 0)
        self.angle = 0

    def can_move_spd(self, dx, dy, maze, spd):
        nr = self.rect.move(dx * spd, dy * spd)
        if nr.left < 0 or nr.right > WIDTH:
            return True   # portal exit — always allowed
        for r in range(len(maze)):
            for c in range(len(maze[0])):
                if maze[r][c] == 1:
                    if nr.colliderect(pygame.Rect(c*TILE_SIZE, r*TILE_SIZE, TILE_SIZE, TILE_SIZE)):
                        return False
        return True

    def can_move(self, dx, dy, maze):
        return self.can_move_spd(dx, dy, maze, 1)

    def portal(self):
        if self.rect.right < 0:
            self.rect.left = WIDTH
        elif self.rect.left > WIDTH:
            self.rect.right = 0


class Ghost(Entity):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.scared = False
        self.scared_timer = 0
        self.eaten = False

    def set_scared(self, duration):
        if not self.eaten:
            self.scared = True
            self.scared_timer = duration

    def update_scared(self, dt):
        if self.scared:
            self.scared_timer -= dt
            if self.scared_timer <= 0:
                self.scared = False
                self.eaten = False

    def choose_dir(self, maze, pac_tile, ghost_speed, chase_chance):
        """Вибирає напрямок руху: BFS до гравця або випадково."""
        spd = ghost_speed

        # Тільки на перетині тайлів змінюємо напрямок
        if self.rect.x % TILE_SIZE != 0 or self.rect.y % TILE_SIZE != 0:
            return

        valid = [d for d in [(1,0),(-1,0),(0,1),(0,-1)]
                 if self.can_move_spd(d[0], d[1], maze, spd)]

        # Не дозволяємо розворот назад (якщо є альтернатива)
        reverse = (-self.dir[0], -self.dir[1])
        if len(valid) > 1 and reverse in valid:
            valid.remove(reverse)

        if not valid:
            return

        # Якщо налякані — рухаємось випадково (тікаємо)
        if self.scared:
            self.dir = random.choice(valid)
            return

        g_tile = tile_of(self.rect)

        # Лінія видимості: якщо на одному рядку або стовпці — завжди переслідуємо
        same_row = (g_tile[1] == pac_tile[1])
        same_col = (g_tile[0] == pac_tile[0])
        force_chase = same_row or same_col

        if force_chase or random.random() < chase_chance:
            best = bfs_next_dir(maze, g_tile, pac_tile)
            if best and best in valid:
                self.dir = best
                return

        # Випадковий рух (або якщо BFS не дав результату)
        if not self.can_move_spd(self.dir[0], self.dir[1], maze, spd):
            self.dir = random.choice(valid)
        elif random.random() < 0.10:
            self.dir = random.choice(valid)


class Bonus:
    def __init__(self, min_ms, max_ms):
        self.active = False
        self.rect = None
        self.spawn_timer = 0
        self.next_spawn = random.randint(min_ms, max_ms)
        self.min_ms = min_ms
        self.max_ms = max_ms

    def update(self, dt, maze):
        self.spawn_timer += dt
        if not self.active:
            if self.spawn_timer >= self.next_spawn:
                self._spawn(maze)
        else:
            if self.spawn_timer >= 10_000:
                self.deactivate()

    def _spawn(self, maze):
        passable = get_passable_tiles(maze)
        if passable:
            tx, ty = random.choice(passable)
            self.rect = pygame.Rect(tx*TILE_SIZE, ty*TILE_SIZE, TILE_SIZE, TILE_SIZE)
            self.active = True
            self.spawn_timer = 0

    def deactivate(self):
        self.active = False
        self.spawn_timer = 0
        self.next_spawn = random.randint(self.min_ms, self.max_ms)

    def draw(self, screen):
        if self.active and self.rect:
            cx = self.rect.x + TILE_SIZE // 2
            cy = self.rect.y + TILE_SIZE // 2
            pygame.draw.circle(screen, (0, 220, 0), (cx, cy), 9)
            pygame.draw.circle(screen, (150, 255, 150), (cx, cy), 5)


# ── Головний клас гри ─────────────────────────────────────────────────────────
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Pac-Man")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 32, bold=True)

        self.pac_frames = load_gif_frames("pacman.gif")
        self.gh_dict = {
            (0, -1): load_gif_frames("ghost_up.gif"),
            (0,  1): load_gif_frames("ghost_down.gif"),
            (-1, 0): load_gif_frames("ghost_left.gif"),
            (1,  0): load_gif_frames("ghost_right.gif"),
            (0,  0): load_gif_frames("ghost_right.gif"),
        }
        self.gh_scared_frames = load_gif_frames("ghost_scared.gif")

        try:
            self.win_bg = pygame.image.load("win_bg.png").convert_alpha()
            self.win_bg = pygame.transform.scale(self.win_bg, (WIDTH, HEIGHT))
        except:
            self.win_bg = None
        try:
            self.lose_bg = pygame.image.load("lose_bg.png").convert_alpha()
            self.lose_bg = pygame.transform.scale(self.lose_bg, (WIDTH, HEIGHT))
        except:
            self.lose_bg = None

        self.menu = Menu(self.screen, self.font, WIDTH, HEIGHT)
        self.state = "MENU"
        self._init_game_state()

    # ── Ініціалізація стану гри ───────────────────────────────────────────────
    def _init_game_state(self):
        diff = self.menu.difficulty
        cfg = DIFFICULTY[diff]

        self.ghost_speed   = cfg["ghost_speed"]
        self.scared_speed  = cfg["scared_speed"]
        self.chase_chance  = cfg["chase_chance"]

        self.maze = [row[:] for row in MAZE]
        self.pacman = Entity(12, 10)

        count = cfg["ghost_count"]
        spawn_pts = (ALL_SPAWN_PTS * 10)[:count]  # беремо потрібну кількість
        self.ghosts = [Ghost(sx, sy) for sx, sy in spawn_pts]
        for g in self.ghosts:
            g.dir = random.choice([(1, 0), (-1, 0)])

        self.score = 0
        self.anim_timer = 0
        self.dots_left = sum(row.count(0) for row in self.maze)
        self.bonus = Bonus(cfg["bonus_min"], cfg["bonus_max"])

    # ── Малювання тексту з тінню ──────────────────────────────────────────────
    def draw_final_text(self, text, color, y_off):
        sh = self.font.render(text, True, (0, 0, 0))
        tx = self.font.render(text, True, color)
        cx = WIDTH // 2 - tx.get_width() // 2
        self.screen.blit(sh, (cx + 3, HEIGHT // 2 + y_off + 3))
        self.screen.blit(tx, (cx, HEIGHT // 2 + y_off))

    # ── Головний цикл ─────────────────────────────────────────────────────────
    def run(self):
        btn_start = btn_diff = None
        sub_btns = {}

        while True:
            dt = self.clock.tick(FPS)

            # ---- Малювання меню (завжди до обробки подій) ----
            if self.state == "MENU":
                btn_start, btn_diff, sub_btns = self.menu.draw()

            # ---- Події ----
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit()

                if ev.type == pygame.MOUSEBUTTONDOWN:
                    if self.state == "MENU" and btn_start:
                        result = self.menu.check_click(ev.pos, btn_start, btn_diff, sub_btns)
                        if result == "GAME":
                            self._init_game_state()
                            self.state = "GAME"
                    elif self.state in ("WIN", "LOSE"):
                        self.state = "MENU"

                if ev.type == pygame.KEYDOWN and self.state == "GAME":
                    p = self.pacman
                    key_map = {
                        pygame.K_UP:    (0, -1),
                        pygame.K_DOWN:  (0,  1),
                        pygame.K_LEFT:  (-1, 0),
                        pygame.K_RIGHT: (1,  0),
                        pygame.K_w:     (0, -1),
                        pygame.K_s:     (0,  1),
                        pygame.K_a:     (-1, 0),
                        pygame.K_d:     (1,  0),
                    }
                    if ev.key in key_map:
                        p.next_dir = key_map[ev.key]

            # ---- Логіка гри ----
            if self.state == "GAME":
                self._update(dt)

            # ---- Фінальні екрани ----
            elif self.state in ("WIN", "LOSE"):
                bg = self.win_bg if self.state == "WIN" else self.lose_bg
                if bg:
                    self.screen.blit(bg, (0, 0))
                else:
                    self.screen.fill((0, 0, 0))
                color = (50, 255, 50) if self.state == "WIN" else (255, 100, 0)
                self.draw_final_text("ПЕРЕМОГА!" if self.state == "WIN" else "ПРОГРАШ!", color, -50)
                self.draw_final_text("КЛІКНІТЬ ДЛЯ МЕНЮ", (255, 255, 255), 20)

            pygame.display.flip()

    # ── Оновлення кадру гри ───────────────────────────────────────────────────
    def _update(self, dt):
        p = self.pacman
        spd = self.ghost_speed

        # Таймери
        self.bonus.update(dt, self.maze)
        for g in self.ghosts:
            g.update_scared(dt)

        # ---- Пак-Мен ----
        pac_spd = PACMAN_SPEED
        on_tile = (p.rect.x % TILE_SIZE == 0 and p.rect.y % TILE_SIZE == 0)

        nd = p.next_dir
        # Дозволяємо миттєвий розворот (протилежний напрямок) навіть між тайлами
        is_reverse = (nd[0] == -p.dir[0] and nd[1] == -p.dir[1]) and nd != (0, 0)
        if is_reverse and p.can_move_spd(nd[0], nd[1], self.maze, pac_spd):
            p.dir = nd
            angle_map = {(1,0): 0, (-1,0): 180, (0,-1): 90, (0,1): 270}
            p.angle = angle_map.get(p.dir, p.angle)
        elif on_tile:
            # Спроба змінити напрямок на перетині тайлів
            if nd != (0, 0) and p.can_move_spd(nd[0], nd[1], self.maze, pac_spd):
                p.dir = nd
                angle_map = {(1,0): 0, (-1,0): 180, (0,-1): 90, (0,1): 270}
                p.angle = angle_map.get(p.dir, p.angle)

            # Збір крапок
            gx = (p.rect.x // TILE_SIZE) % 25
            gy = p.rect.y // TILE_SIZE
            if 0 <= gy < len(self.maze) and self.maze[gy][gx] == 0:
                self.maze[gy][gx] = 2
                self.score += 10
                self.dots_left -= 1
                if self.dots_left == 0:
                    self.state = "WIN"

        if p.can_move_spd(p.dir[0], p.dir[1], self.maze, pac_spd):
            p.rect.x += p.dir[0] * pac_spd
            p.rect.y += p.dir[1] * pac_spd
        p.portal()

        # ---- Бонус ----
        if self.bonus.active and self.bonus.rect and p.rect.colliderect(self.bonus.rect):
            self.score += 50
            self.bonus.deactivate()
            for g in self.ghosts:
                if not g.eaten:
                    g.set_scared(GHOST_SCARED_DURATION)

        # ---- Привиди ----
        pac_tile = tile_of(p.rect)
        for g in self.ghosts:
            g_spd = self.scared_speed if g.scared else spd
            g.choose_dir(self.maze, pac_tile, g_spd, self.chase_chance)

            if g.rect.left < 0 or g.rect.right > WIDTH:
                g.rect.x += g.dir[0] * g_spd
            else:
                if g.can_move_spd(g.dir[0], g.dir[1], self.maze, g_spd):
                    g.rect.x += g.dir[0] * g_spd
                    g.rect.y += g.dir[1] * g_spd
            g.portal()

        # ---- Малювання ----
        self.screen.fill((0, 0, 0))

        # Лабіринт і крапки
        for r in range(len(self.maze)):
            for c in range(len(self.maze[0])):
                if self.maze[r][c] == 1:
                    pygame.draw.rect(self.screen, (0, 0, 255),
                                     (c*TILE_SIZE+2, r*TILE_SIZE+2, TILE_SIZE-4, TILE_SIZE-4))
                elif self.maze[r][c] == 0:
                    pygame.draw.circle(self.screen, (255, 255, 255),
                                       (c*TILE_SIZE+TILE_SIZE//2, r*TILE_SIZE+TILE_SIZE//2), 4)

        self.bonus.draw(self.screen)

        # Пак-Мен
        self.anim_timer += 1
        f_p = (self.anim_timer // 6) % len(self.pac_frames)
        self.screen.blit(pygame.transform.rotate(self.pac_frames[f_p], p.angle), p.rect)

        # Привиди + зіткнення
        for g in self.ghosts:
            if g.scared:
                frame = self.gh_scared_frames[(self.anim_timer // 10) % len(self.gh_scared_frames)]
            else:
                c_gh = self.gh_dict.get(g.dir, self.gh_dict[(1, 0)])
                frame = c_gh[(self.anim_timer // 10) % len(c_gh)]
            self.screen.blit(frame, g.rect)

            if p.rect.colliderect(g.rect):
                if g.scared and not g.eaten:
                    self.score += 200
                    g.eaten = True
                    g.scared = False
                    sx, sy = random.choice(ALL_SPAWN_PTS)
                    g.rect = pygame.Rect(sx*TILE_SIZE, sy*TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    g.dir = random.choice([(1, 0), (-1, 0)])
                elif not g.scared:
                    self.state = "LOSE"

        # Рахунок
        self.screen.blit(
            self.font.render(f"Score: {self.score}", True, (255, 255, 255)),
            (10, HEIGHT - 45))


if __name__ == "__main__":
    Game().run()
