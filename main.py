import asyncio
import random
import sys
import pygame

# Initialize Pygame
pygame.init()

# Screen settings
WIDTH, HEIGHT = 900, 650
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pygame Blackjack")
CLOCK = pygame.time.Clock()

# Colors
FELT_GREEN = (24, 110, 56)
DARK_GREEN = (15, 75, 38)
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
RED = (200, 30, 30)
GOLD = (245, 195, 65)
GRAY = (180, 180, 180)
CARD_BACK_BLUE = (35, 85, 165)

# Fonts
FONT_LARGE = pygame.font.SysFont("arial", 36, bold=True)
FONT_MEDIUM = pygame.font.SysFont("arial", 24, bold=True)
FONT_CARD = pygame.font.SysFont("arial", 22, bold=True)
FONT_SMALL_SUIT = pygame.font.SysFont("arial", 14, bold=True)

# Card definitions (using suit names for shape rendering)
SUITS = ["SPADE", "HEART", "DIAMOND", "CLUB"]
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]


class Deck:
    def __init__(self):
        self.cards = [(rank, suit) for suit in SUITS for rank in RANKS]
        random.shuffle(self.cards)

    def deal(self):
        if not self.cards:
            self.__init__()
        return self.cards.pop()


def calculate_hand_value(hand):
    value = 0
    aces = 0
    for rank, _ in hand:
        if rank in ["J", "Q", "K"]:
            value += 10
        elif rank == "A":
            aces += 1
            value += 11
        else:
            value += int(rank)

    while value > 21 and aces:
        value -= 10
        aces -= 1
    return value


class Button:
    def __init__(self, x, y, width, height, text, color, hover_color):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color

    def draw(self, surface):
        mouse_pos = pygame.mouse.get_pos()
        current_color = self.hover_color if self.rect.collidepoint(mouse_pos) else self.color
        pygame.draw.rect(surface, current_color, self.rect, border_radius=8)
        pygame.draw.rect(surface, WHITE, self.rect, width=2, border_radius=8)

        text_surf = FONT_MEDIUM.render(self.text, True, BLACK)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def is_clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


def draw_suit_shape(surface, suit, cx, cy, size, color):
    if suit == "DIAMOND":
        pts = [(cx, cy - size), (cx + size, cy), (cx, cy + size), (cx - size, cy)]
        pygame.draw.polygon(surface, color, pts)
    elif suit == "SPADE":
        top_pts = [(cx, cy - size), (cx + size, cy + size // 4), (cx - size, cy + size // 4)]
        pygame.draw.polygon(surface, color, top_pts)
        pygame.draw.circle(surface, color, (cx - size // 3, cy + size // 4), size // 3)
        pygame.draw.circle(surface, color, (cx + size // 3, cy + size // 4), size // 3)
        pygame.draw.rect(surface, color, (cx - size // 6, cy + size // 4, size // 3, size // 2))
    elif suit == "HEART":
        pygame.draw.circle(surface, color, (cx - size // 3, cy - size // 4), size // 3)
        pygame.draw.circle(surface, color, (cx + size // 3, cy - size // 4), size // 3)
        bot_pts = [
            (cx - int(size * 0.65), cy - size // 6),
            (cx + int(size * 0.65), cy - size // 6),
            (cx, cy + size),
        ]
        pygame.draw.polygon(surface, color, bot_pts)
    elif suit == "CLUB":
        r = size // 3
        pygame.draw.circle(surface, color, (cx, cy - r), r)
        pygame.draw.circle(surface, color, (cx - r, cy + r // 2), r)
        pygame.draw.circle(surface, color, (cx + r, cy + r // 2), r)
        pygame.draw.rect(surface, color, (cx - size // 6, cy + r // 2, size // 3, size // 2))


def draw_card(surface, card, x, y, hidden=False):
    card_w, card_h = 90, 130
    rect = pygame.Rect(x, y, card_w, card_h)

    if hidden:
        pygame.draw.rect(surface, CARD_BACK_BLUE, rect, border_radius=8)
        pygame.draw.rect(surface, WHITE, rect, width=3, border_radius=8)
        inner_rect = rect.inflate(-14, -14)
        pygame.draw.rect(surface, WHITE, inner_rect, width=1, border_radius=4)
        return

    # Card face
    pygame.draw.rect(surface, WHITE, rect, border_radius=8)
    pygame.draw.rect(surface, BLACK, rect, width=2, border_radius=8)

    rank, suit = card
    color = RED if suit in ["HEART", "DIAMOND"] else BLACK

    # Top-left rank & small suit shape
    rank_surf = FONT_CARD.render(rank, True, color)
    surface.blit(rank_surf, (x + 8, y + 6))
    draw_suit_shape(surface, suit, x + 17, y + 40, 8, color)

    # Center suit shape
    draw_suit_shape(surface, suit, rect.centerx, rect.centery + 4, 22, color)

    # Bottom-right suit label for quick reading
    suit_tag = FONT_SMALL_SUIT.render(suit[0], True, color)
    surface.blit(suit_tag, (x + card_w - 18, y + card_h - 22))


class BlackjackGame:
    def __init__(self):
        self.deck = Deck()
        self.player_hand = []
        self.dealer_hand = []
        self.game_over = False
        self.message = ""
        self.wins = 0
        self.losses = 0
        self.ties = 0

        self.hit_btn = Button(260, 550, 160, 50, "HIT", GOLD, (255, 220, 110))
        self.stand_btn = Button(480, 550, 160, 50, "STAND", GRAY, WHITE)
        self.again_btn = Button(350, 550, 200, 50, "PLAY AGAIN", GOLD, (255, 220, 110))

        self.reset_round()

    def reset_round(self):
        if len(self.deck.cards) < 15:
            self.deck = Deck()

        self.player_hand = [self.deck.deal(), self.deck.deal()]
        self.dealer_hand = [self.deck.deal(), self.deck.deal()]
        self.game_over = False
        self.message = ""

        player_val = calculate_hand_value(self.player_hand)
        dealer_val = calculate_hand_value(self.dealer_hand)
        if player_val == 21 or dealer_val == 21:
            self.game_over = True
            if player_val == 21 and dealer_val == 21:
                self.message = "Both have Blackjack! Push (Tie)."
                self.ties += 1
            elif player_val == 21:
                self.message = "Blackjack! You Win!"
                self.wins += 1
            else:
                self.message = "Dealer has Blackjack! You Lose."
                self.losses += 1

    def hit(self):
        if not self.game_over:
            self.player_hand.append(self.deck.deal())
            if calculate_hand_value(self.player_hand) > 21:
                self.game_over = True
                self.message = "Bust! You exceeded 21. Dealer Wins."
                self.losses += 1

    def stand(self):
        if not self.game_over:
            self.game_over = True
            while calculate_hand_value(self.dealer_hand) < 17:
                self.dealer_hand.append(self.deck.deal())

            player_val = calculate_hand_value(self.player_hand)
            dealer_val = calculate_hand_value(self.dealer_hand)

            if dealer_val > 21:
                self.message = "Dealer Busts! You Win!"
                self.wins += 1
            elif player_val > dealer_val:
                self.message = "You Win!"
                self.wins += 1
            elif dealer_val > player_val:
                self.message = "Dealer Wins!"
                self.losses += 1
            else:
                self.message = "Push! It's a Tie."
                self.ties += 1

    def draw(self, surface):
        surface.fill(FELT_GREEN)

        pygame.draw.rect(surface, DARK_GREEN, (0, 0, WIDTH, 60))
        title_surf = FONT_MEDIUM.render("BLACKJACK", True, GOLD)
        surface.blit(title_surf, (25, 16))

        score_text = f"Wins: {self.wins}   Losses: {self.losses}   Ties: {self.ties}"
        score_surf = FONT_MEDIUM.render(score_text, True, WHITE)
        surface.blit(score_surf, (WIDTH - score_surf.get_width() - 25, 16))

        dealer_score = calculate_hand_value(self.dealer_hand) if self.game_over else "?"
        dealer_label = FONT_MEDIUM.render(f"Dealer's Hand: {dealer_score}", True, WHITE)
        surface.blit(dealer_label, (80, 90))

        for i, card in enumerate(self.dealer_hand):
            hide_card = (i == 1 and not self.game_over)
            draw_card(surface, card, 80 + i * 105, 130, hidden=hide_card)

        player_score = calculate_hand_value(self.player_hand)
        player_label = FONT_MEDIUM.render(f"Your Hand: {player_score}", True, WHITE)
        surface.blit(player_label, (80, 310))

        for i, card in enumerate(self.player_hand):
            draw_card(surface, card, 80 + i * 105, 350, hidden=False)

        if self.message:
            msg_surf = FONT_LARGE.render(self.message, True, GOLD)
            msg_rect = msg_surf.get_rect(center=(WIDTH // 2, 510))
            surface.blit(msg_surf, msg_rect)

        if not self.game_over:
            self.hit_btn.draw(surface)
            self.stand_btn.draw(surface)
        else:
            self.again_btn.draw(surface)


async def main():
    game = BlackjackGame()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if not game.game_over:
                if game.hit_btn.is_clicked(event):
                    game.hit()
                elif game.stand_btn.is_clicked(event):
                    game.stand()
            else:
                if game.again_btn.is_clicked(event):
                    game.reset_round()

        game.draw(SCREEN)
        pygame.display.flip()
        CLOCK.tick(60)
        await asyncio.sleep(0)


if __name__ == "__main__":
    asyncio.run(main())