import pygame
import random
import sys

# ==========================================
# 1. CONSTANTS & SHAPES
# ==========================================
COLS = 15
ROWS = 20
BLOCK_SIZE = 30

PLAY_WIDTH = COLS * BLOCK_SIZE
PLAY_HEIGHT = ROWS * BLOCK_SIZE
SCREEN_WIDTH = PLAY_WIDTH + 220  # Wider side panel for UI
SCREEN_HEIGHT = PLAY_HEIGHT

# RGB Colors
BLACK = (15, 15, 20)
GRID_GRAY = (40, 40, 50)
WHITE = (255, 255, 255)
RED = (240, 50, 50)
PANEL_BG = (25, 25, 35)

SHAPES = {
    'I': {'shape': [[1, 1, 1, 1]], 'color': (0, 240, 240)},
    'O': {'shape': [[1, 1], [1, 1]], 'color': (240, 240, 0)},
    'T': {'shape': [[0, 1, 0], [1, 1, 1]], 'color': (160, 0, 240)},
    'S': {'shape': [[0, 1, 1], [1, 1, 0]], 'color': (0, 240, 0)},
    'Z': {'shape': [[1, 1, 0], [0, 1, 1]], 'color': (240, 0, 0)},
    'J': {'shape': [[1, 0, 0], [1, 1, 1]], 'color': (0, 0, 240)},
    'L': {'shape': [[0, 0, 1], [1, 1, 1]], 'color': (240, 160, 0)}
}


# ==========================================
# 2. TETROMINO CLASS
# ==========================================
class Tetromino:
    def __init__(self, shape_key):
        self.shape_key = shape_key
        self.matrix = [row[:] for row in SHAPES[shape_key]['shape']]
        self.color = SHAPES[shape_key]['color']
        self.x = COLS // 2 - len(self.matrix[0]) // 2
        self.y = 0

    def get_rotated_matrix(self):
        return [list(row) for row in zip(*self.matrix[::-1])]


# ==========================================
# 3. TETRIS GAME CLASS
# ==========================================
class TetrisGame:
    def __init__(self):
        self.grid = [[None for _ in range(COLS)] for _ in range(ROWS)]
        self.current_piece = self.spawn_random_piece()
        self.next_piece = self.spawn_random_piece()
        
        # Hold piece variables
        self.held_piece_key = None
        self.can_hold = True  # Prevents infinite swapping in the same turn
        
        # Scoring & Leveling
        self.score = 0
        self.lines_cleared_total = 0
        self.level = 1
        
        self.game_over = False

        self.paused = False
        self.high_score = self.load_high_score()

    def spawn_random_piece(self):
        """Pure random piece selection."""
        random_key = random.choice(list(SHAPES.keys()))
        return Tetromino(random_key)

    def is_valid_position(self, piece, offset_x=0, offset_y=0, test_matrix=None):
        matrix = test_matrix if test_matrix is not None else piece.matrix

        for r, row in enumerate(matrix):
            for c, val in enumerate(row):
                if val == 1:
                    new_x = piece.x + c + offset_x
                    new_y = piece.y + r + offset_y

                    if new_x < 0 or new_x >= COLS:
                        return False
                    if new_y >= ROWS:
                        return False
                    if new_y >= 0 and self.grid[new_y][new_x] is not None:
                        return False
        return True

    def move(self, dx, dy):
        if self.is_valid_position(self.current_piece, offset_x=dx, offset_y=dy):
            self.current_piece.x += dx
            self.current_piece.y += dy
            return True
        return False

    def rotate_piece(self):
        rotated = self.current_piece.get_rotated_matrix()
        if self.is_valid_position(self.current_piece, test_matrix=rotated):
            self.current_piece.matrix = rotated
        else:
            for nudge in [-1, 1, -2, 2]:
                if self.is_valid_position(self.current_piece, offset_x=nudge, test_matrix=rotated):
                    self.current_piece.x += nudge
                    self.current_piece.matrix = rotated
                    break

    def get_ghost_y(self):
        drop_distance = 0
        while self.is_valid_position(self.current_piece, offset_y=drop_distance + 1):
            drop_distance += 1
        return self.current_piece.y + drop_distance

    def hard_drop(self):
        drop_dist = self.get_ghost_y() - self.current_piece.y
        self.current_piece.y = self.get_ghost_y()
        self.score += drop_dist * 2  # Bonus points for hard drop
        self.lock_piece()

    def hold_piece(self):
        """Swaps the current piece with the held piece slot."""
        if not self.can_hold:
            return

        current_key = self.current_piece.shape_key
        if self.held_piece_key is None:
            self.held_piece_key = current_key
            self.current_piece = self.next_piece
            self.next_piece = self.spawn_random_piece()
        else:
            held = self.held_piece_key
            self.held_piece_key = current_key
            self.current_piece = Tetromino(held)

        self.can_hold = False

    def lock_piece(self):
        piece = self.current_piece
        for r, row in enumerate(piece.matrix):
            for c, val in enumerate(row):
                if val == 1:
                    grid_y = piece.y + r
                    grid_x = piece.x + c
                    if 0 <= grid_y < ROWS and 0 <= grid_x < COLS:
                        self.grid[grid_y][grid_x] = piece.color

        self.clear_lines()

        # Advance piece queue
        self.current_piece = self.next_piece
        self.next_piece = self.spawn_random_piece()
        self.can_hold = True  # Reset hold permission for the new turn

        if not self.is_valid_position(self.current_piece):
            self.game_over = True
            self.save_high_score()

    def clear_lines(self):
        remaining_rows = [row for row in self.grid if any(cell is None for cell in row)]
        cleared = ROWS - len(remaining_rows)

        if cleared > 0:
            self.lines_cleared_total += cleared
            
            # Classic scoring: 100, 300, 500, 800 multiplied by current level
            base_scores = {1: 100, 2: 300, 3: 500, 4: 800}
            self.score += base_scores.get(cleared, 800) * self.level

            # Level up every 10 lines
            self.level = 1 + self.lines_cleared_total // 10

        for _ in range(cleared):
            remaining_rows.insert(0, [None for _ in range(COLS)])

        self.grid = remaining_rows
        return cleared

    def load_high_score(self):
        try:
            with open("highscore.txt", "r") as f:
                return int(f.read().strip() or 0)
        except (FileNotFoundError, ValueError):
            return 0

    def save_high_score(self):
        if self.score > self.high_score:
            self.high_score = self.score
            with open("highscore.txt", "w") as f:
                f.write(str(self.high_score))


# ==========================================
# 4. RENDERER & MAIN LOOP
# ==========================================
def draw_ui(screen, game, font, small_font):
    # Draw side panel background
    panel_rect = pygame.Rect(PLAY_WIDTH, 0, SCREEN_WIDTH - PLAY_WIDTH, SCREEN_HEIGHT)
    pygame.draw.rect(screen, PANEL_BG, panel_rect)
    pygame.draw.line(screen, WHITE, (PLAY_WIDTH, 0), (PLAY_WIDTH, SCREEN_HEIGHT), 2)

    # 1. Score & Level Text
    score_label = small_font.render("SCORE", True, WHITE)
    score_val = font.render(str(game.score), True, WHITE)
    level_label = small_font.render("LEVEL", True, WHITE)
    level_val = font.render(str(game.level), True, WHITE)
    lines_label = small_font.render("LINES", True, WHITE)
    lines_val = font.render(str(game.lines_cleared_total), True, WHITE)

    screen.blit(score_label, (PLAY_WIDTH + 20, 20))
    screen.blit(score_val, (PLAY_WIDTH + 20, 45))

    screen.blit(level_label, (PLAY_WIDTH + 20, 95))
    screen.blit(level_val, (PLAY_WIDTH + 20, 120))

    screen.blit(lines_label, (PLAY_WIDTH + 20, 170))
    screen.blit(lines_val, (PLAY_WIDTH + 20, 195))

    # 2. Hold Box
    hold_label = small_font.render("HOLD (C)", True, WHITE)
    screen.blit(hold_label, (PLAY_WIDTH + 20, 250))
    pygame.draw.rect(screen, GRID_GRAY, (PLAY_WIDTH + 20, 275, 120, 80), 2)
    
    if game.held_piece_key:
        held_mat = SHAPES[game.held_piece_key]['shape']
        held_col = SHAPES[game.held_piece_key]['color']
        for r, row in enumerate(held_mat):
            for c, val in enumerate(row):
                if val == 1:
                    block_rect = pygame.Rect(
                        PLAY_WIDTH + 45 + c * 20,
                        + 295 + r * 20,
                        20, 20
                    )
                    pygame.draw.rect(screen, held_col, block_rect)

    # 3. Next Piece Box
    next_label = small_font.render("NEXT", True, WHITE)
    screen.blit(next_label, (PLAY_WIDTH + 20, 380))
    pygame.draw.rect(screen, GRID_GRAY, (PLAY_WIDTH + 20, 405, 120, 80), 2)

    next_key = game.next_piece.shape_key
    next_mat = SHAPES[next_key]['shape']
    next_col = SHAPES[next_key]['color']
    for r, row in enumerate(next_mat):
        for c, val in enumerate(row):
            if val == 1:
                block_rect = pygame.Rect(
                    PLAY_WIDTH + 45 + c * 20,
                    425 + r * 20,
                    20, 20
                )
                pygame.draw.rect(screen, next_col, block_rect)


def draw_window(screen, game, font, small_font):
    screen.fill(BLACK)

    # 1. Grid & Locked Blocks
    for row in range(ROWS):
        for col in range(COLS):
            rect = pygame.Rect(col * BLOCK_SIZE, row * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
            if game.grid[row][col] is not None:
                pygame.draw.rect(screen, game.grid[row][col], rect)
            pygame.draw.rect(screen, GRID_GRAY, rect, 1)

    if not game.game_over:
        piece = game.current_piece
        ghost_y = game.get_ghost_y()

        # 2. Ghost Piece
        for r, row in enumerate(piece.matrix):
            for c, val in enumerate(row):
                if val == 1:
                    ghost_rect = pygame.Rect(
                        (piece.x + c) * BLOCK_SIZE,
                        (ghost_y + r) * BLOCK_SIZE,
                        BLOCK_SIZE,
                        BLOCK_SIZE
                    )
                    pygame.draw.rect(screen, piece.color, ghost_rect, 2)

        # 3. Falling Piece
        for r, row in enumerate(piece.matrix):
            for c, val in enumerate(row):
                if val == 1:
                    rect = pygame.Rect(
                        (piece.x + c) * BLOCK_SIZE,
                        (piece.y + r) * BLOCK_SIZE,
                        BLOCK_SIZE,
                        BLOCK_SIZE
                    )
                    pygame.draw.rect(screen, piece.color, rect)
                    pygame.draw.rect(screen, BLACK, rect, 1)

    # Playfield border
    pygame.draw.rect(screen, WHITE, (0, 0, PLAY_WIDTH, PLAY_HEIGHT), 2)

    # Draw Side UI Panel
    draw_ui(screen, game, font, small_font)

    # Game Over Overlay
    if game.game_over:
        over_text = font.render("GAME OVER", True, RED)
        restart_text = small_font.render("Press R to Restart", True, WHITE)
        screen.blit(over_text, (PLAY_WIDTH // 2 - over_text.get_width() // 2, PLAY_HEIGHT // 2 - 30))
        screen.blit(restart_text, (PLAY_WIDTH // 2 - restart_text.get_width() // 2, PLAY_HEIGHT // 2 + 10))

    pygame.display.update()


def main():
    pygame.init()
    pygame.key.set_repeat(250, 50)  # DAS Key Repeat for smooth left/right movement

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("CS 191 Tetris - Final")
    clock = pygame.time.Clock()
    
    font = pygame.font.SysFont("consolas", 24, bold=True)
    small_font = pygame.font.SysFont("consolas", 18, bold=True)

    game = TetrisGame()

    fall_time = 0
    
    running = True
    while running:
        fall_time += clock.get_rawtime()
        clock.tick(60)

        # Dynamic gravity speed based on level: drops faster as level increases
        fall_speed = max(100, 500 - (game.level - 1) * 40)

        if not game.game_over and fall_time >= fall_speed:
            fall_time = 0
            if not game.move(0, 1):
                game.lock_piece()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if game.game_over:
                    if event.key == pygame.K_r:
                        game = TetrisGame()
                else:
                    if event.key == pygame.K_LEFT:
                        game.move(-1, 0)
                    elif event.key == pygame.K_RIGHT:
                        game.move(1, 0)
                    elif event.key == pygame.K_DOWN:
                        if game.move(0, 1):
                            game.score += 1
                            fall_time = 0
                    elif event.key == pygame.K_UP:
                        game.rotate_piece()
                    elif event.key == pygame.K_SPACE:
                        game.hard_drop()
                        fall_time = 0
                    elif event.key == pygame.K_c or event.key == pygame.K_LSHIFT:
                        game.hold_piece()
                    elif event.key == pygame.K_p and not game.game_over:
                        game.paused = not game.paused

        draw_window(screen, game, font, small_font)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()