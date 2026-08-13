import pygame
import requests
import os
import sys

# Configuration
API_BASE_URL = "http://127.0.0.1:8000" # Update this to your deployed backend URL
SCREEN_WIDTH = 720
SCREEN_HEIGHT = 720
POSTER_WIDTH = 150
POSTER_HEIGHT = 220
GRID_COLS = 4
PADDING = 20

# Colors
BG_COLOR = (20, 20, 20)
TEXT_COLOR = (255, 255, 255)
HIGHLIGHT_COLOR = (229, 9, 20) # Netflix red

class DriveStreamClient:
    def __init__(self):
        pygame.init()
        # Fullscreen on the XF40H console, windowed for local testing
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("DriveStream")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        
        self.movies = []
        self.selected_index = 0
        
        self.load_movies()

    def load_movies(self):
        try:
            response = requests.get(f"{API_BASE_URL}/movies")
            if response.status_code == 200:
                self.movies = response.json().get("movies", [])
            else:
                print(f"Error loading movies: {response.status_code}")
        except Exception as e:
            print(f"Failed to connect to backend: {e}")

    def draw_grid(self):
        self.screen.fill(BG_COLOR)
        
        if not self.movies:
            text = self.font.render("Loading movies... or failed to connect.", True, TEXT_COLOR)
            self.screen.blit(text, (50, SCREEN_HEIGHT // 2))
            return

        # Calculate grid layout
        start_x = PADDING
        start_y = PADDING
        
        for i, movie in enumerate(self.movies):
            row = i // GRID_COLS
            col = i % GRID_COLS
            
            x = start_x + col * (POSTER_WIDTH + PADDING)
            y = start_y + row * (POSTER_HEIGHT + PADDING)
            
            # Draw placeholder poster (a colored rectangle)
            rect = pygame.Rect(x, y, POSTER_WIDTH, POSTER_HEIGHT)
            
            # Highlight selected movie
            if i == self.selected_index:
                pygame.draw.rect(self.screen, HIGHLIGHT_COLOR, rect, 5)
            else:
                pygame.draw.rect(self.screen, (50, 50, 50), rect)
            
            # Draw movie title (trimmed)
            title = movie.get('name', 'Unknown')
            # Remove extension if present
            if '.' in title:
                title = title.rsplit('.', 1)[0]
                
            text = self.font.render(title[:15], True, TEXT_COLOR)
            self.screen.blit(text, (x + 5, y + POSTER_HEIGHT - 30))

    def play_movie(self, file_id):
        # Fetch stream URL and token
        try:
            response = requests.get(f"{API_BASE_URL}/movies/{file_id}/stream")
            if response.status_code == 200:
                data = response.json()
                stream_url = data['stream_url']
                token = data['access_token']
                
                print(f"Playing {file_id}...")
                
                # Launch mpv gracefully. We minimize pygame overhead by quitting or suspending
                # Here we just use os.system, which blocks until mpv closes.
                command = f'mpv --aspect=16:9 --http-header-fields="Authorization: Bearer {token}" "{stream_url}"'
                
                # We can temporarily hide the pygame window or just let it be covered
                os.system(command)
                
                # After mpv closes, it returns here and Pygame resumes rendering
            else:
                print(f"Error getting stream info: {response.status_code}")
        except Exception as e:
            print(f"Failed to play movie: {e}")

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    
                    if not self.movies:
                        continue
                        
                    # Navigation (Arrow keys / D-Pad)
                    if event.key == pygame.K_RIGHT:
                        self.selected_index = min(self.selected_index + 1, len(self.movies) - 1)
                    elif event.key == pygame.K_LEFT:
                        self.selected_index = max(self.selected_index - 1, 0)
                    elif event.key == pygame.K_DOWN:
                        if self.selected_index + GRID_COLS < len(self.movies):
                            self.selected_index += GRID_COLS
                    elif event.key == pygame.K_UP:
                        if self.selected_index - GRID_COLS >= 0:
                            self.selected_index -= GRID_COLS
                            
                    # Selection ('A' button / Enter)
                    elif event.key == pygame.K_RETURN:
                        selected_movie = self.movies[self.selected_index]
                        self.play_movie(selected_movie['id'])

            self.draw_grid()
            pygame.display.flip()
            self.clock.tick(30)
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    app = DriveStreamClient()
    app.run()
