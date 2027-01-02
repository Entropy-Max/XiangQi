from Xiangqi import common 
from Xiangqi.common import piece_map_etc

from PIL import Image, ImageDraw, ImageFont
#from IPython.display import display
import math

def _value_to_color(v, vmax,
                    positive_color=(255, 192, 203),
                    negative_color=(0, 180, 0)):

    if v >= 0:
        t = min(v / vmax, 1.0)

        r = int(255 + (positive_color[0] - 255) * t)
        g = int(255 + (positive_color[1] - 255) * t)
        b = int(255 + (positive_color[2] - 255) * t)

    else:
        t = min(-v / vmax, 1.0)

        r = int(255 + (negative_color[0] - 255) * t)
        g = int(255 + (negative_color[1] - 255) * t)
        b = int(255 + (negative_color[2] - 255) * t)

    return (r, g, b)

def draw_arrow(draw, start, end, cell_size, color='green', width=3):

    x1, y1 = start
    x2, y2 = end

    # Direction vector
    dx = x2 - x1
    dy = y2 - y1

    length = math.sqrt(dx**2 + dy**2)

    if length == 0:
        return

    ux = dx / length
    uy = dy / length

    # Shorten arrow at both ends to avoid covering pieces
    offset = cell_size * 0.38

    sx = x1 + ux * offset
    sy = y1 + uy * offset

    ex = x2 - ux * offset
    ey = y2 - uy * offset

    # Draw arrow line
    draw.line((sx, sy, ex, ey), fill=color, width=width)

    # Arrowhead
    head_length = cell_size * 0.18
    head_width = cell_size * 0.12

    px = -uy
    py = ux

    p1 = (ex, ey)

    p2 = (
        ex - ux * head_length + px * head_width,
        ey - uy * head_length + py * head_width
    )

    p3 = (
        ex - ux * head_length - px * head_width,
        ey - uy * head_length - py * head_width
    )

    draw.polygon([p1, p2, p3], fill=color)    

def flip_turn(fen_string):
    results= fen_string.split (' ')
    fen_string=results[0]
    turn=results[1]
    if turn=='w':
        turn='b'
    elif turn=='b':
        turn='w'

    return fen_string+' ' +turn
    
class FEN:
    def __init__(self, fen):

        # Supports long format separated by white space 
        fenparts = fen.strip().split()

        self.turn_red = True

        if len(fenparts)>1:
            # usually six parts, ignore the rest parts
            self.turn_red = fenparts[1].lower() in ['w','r']

        self.fen = fenparts[0]   
        self.fens= [self.fen]
        
        self.board = [] # matrix 
        self._to_matrix()

        self.pieces = {}
        self.piece_counts = {}
        self.init_piece_counts()

        errors = self.validate()

        if errors:
            print("Invalid board:")
            for error in errors:
                print(error)
        else:
            print(self.get_piece_description())
    
    def __str__(self):
        return f"FEN(fen={self.fen})"

    def get(self):
        turn = 'w' if self.turn_red else 'b'
        return f'{self.fen} {turn}'

    def crossed_river(self, piece, r):
     
        side = 'b' if self._is_red_top() else 'w'

        # Determine whether the soldier is on its own side
        if piece == 'P':  # Red
            own_side = (r >= 5) if side == 'w' else (r <= 4)

        elif piece == 'p':  # Black
            own_side = (r <= 4) if side == 'w' else (r >= 5)

        # Before crossing: only even columns
        # After crossing: all columns
        
        return not own_side 
    
    def validate(self):

        # handle with two perspectives 
        
        errors = [] 
        side = 'w'

        # Missing king has hihgest priority
        # Check whether both kings exist

        red_king = self.find_king('w')
        black_king = self.find_king('b')

        if red_king is None :
            errors.append("Red king is missing!")
            return errors

        if black_king is None:
            errors.append("Black king is missing!")
            return errors

        if red_king is not None and black_king is not None:
            side = 'b' if self._is_red_top() else 'w'
            
            # validate flying general
        
            if self.flying_general():
                errors.append("Flying general!")
                return errors

        # validate pieces numbers 
        
        max_counts = {
            'R': 2, 'N': 2, 'B': 2, 'A': 2, 'K': 1, 'C': 2, 'P': 5,
            'r': 2, 'n': 2, 'b': 2, 'a': 2, 'k': 1, 'c': 2, 'p': 5
        }

        for piece, maximum in max_counts.items():
            count = self.piece_counts.get(piece, 0)

            if count > maximum:
                errors.append(
                    f"{piece}: {count} found, maximum allowed {maximum}"
                )

        # validate pieces mobility regime 
        
        white_advisor = {
            (9, 3), (9, 5), (8, 4), (7, 3), (7, 5)
        }

        black_advisor = {
            (0, 3), (0, 5), (1, 4), (2, 3), (2, 5)
        }

        white_elephant = {
            (9, 2), (9, 6),
            (7, 0), (7, 4), (7, 8),
            (5, 2), (5, 6)
        }

        black_elephant = {
            (4, 2), (4, 6),
            (2, 0), (2, 4), (2, 8),
            (0, 2), (0, 6)
        }

        white_king = {
            (9, 3), (9, 4), (9,5),
            (8, 3), (8, 4), (8, 5),
            (7, 3), (7, 4), (7,5)
        }

        black_king = {
            (0, 3), (0, 4), (0,5),
            (1, 3), (1, 4), (1, 5),
            (2, 3), (2, 4), (2,5)
        }
        
        regions = {
            'A': white_advisor,
            'a': black_advisor,
            'B': white_elephant,
            'b': black_elephant,
            'K': white_king,
            'k': black_king
        }

        def rotate_position(r, c, side):
            if side == 'b':
                return (9 - r, 8 - c)
            return (r, c)
    
        for piece, positions in self.pieces.items():

            if piece in regions: # advisor,bishop,king
                for r, c in positions:
                    r,c = rotate_position(r,c,side)
                    if (r, c) not in regions[piece]:
                        errors.append(
                            f'{piece} at ({r}, {c}) outside mobility region'
                    )

            elif piece =='P':
                for r, c in positions:
                    if not 0 <= r <= 6 and side == 'w':
                        errors.append(
                            f'{piece} at ({r}, {c}) outside mobility region'
                        )
                    elif not 3 <= r <= 9 and side == 'b':
                        errors.append(
                            f'{piece} at ({r}, {c}) outside mobility region'
                        )
                    elif not self.crossed_river(piece,r) and c % 2 != 0:
                        errors.append(
                            f'{piece} at ({r}, {c}) outside mobility region'
                        )

            elif piece == 'p':
                for r, c in positions:
                    if not 0 <= r <= 6 and side == 'b':
                        errors.append(
                            f'{piece} at ({r}, {c}) outside mobility region'
                        )
                    elif not 3 <= r <= 9 and side == 'w':
                        errors.append(
                            f'{piece} at ({r}, {c}) outside mobility region'
                        )
                    elif not self.crossed_river(piece,r) and c % 2 != 0:
                        errors.append(
                            f'{piece} at ({r}, {c}) outside mobility region'
                        )
        
        if len(self.board)!=10: 
            errors.append("Warning: 10 ranks Expected")
        
        for rank in self.board:
           
            if len(rank)!=9:
                errors.append(f"Warning: 9 files expected in rank {rank}")

            for each in rank: 
                if not(each in 'PRCBANKprcbank123456789.'):
                    errors.append("PRCBANKprcbank123456789. expected!")

        return errors

    def _to_matrix(self):

        self.board=[]

        rows = self.fen.split('/')

        for row in rows:
            expanded_row = []
            for ch in row:
                if ch.isdigit():
                    expanded_row.extend(['.'] * int(ch))  # empty squares
                else:
                    expanded_row.append(ch)
            self.board.append(expanded_row)

    def _from_matrix(self):
        """Convert a 10×9 Xiangqi board matrix back into a FEN string."""
        fen_rows = []

        for row in self.board:
            fen_row = ''
            empty = 0

            for cell in row:
                if cell == '.':
                    empty += 1
                else:
                    if empty > 0:
                        fen_row += str(empty)
                        empty = 0
                    fen_row += cell

            # Add any remaining empty squares at the end
            if empty > 0:
                fen_row += str(empty)

            fen_rows.append(fen_row)

        self.fen = '/'.join(fen_rows)

    def init_piece_counts(self):
        for r, row in enumerate(self.board):
            for c, cell in enumerate(row):
                if cell == '.':
                    continue
                if cell not in self.pieces:
                    self.pieces[cell] = []
                self.pieces[cell].append((r,c))
                count = self.piece_counts.get(cell, 0) + 1
                self.piece_counts[cell] = count

    def get_piece_description(self):

        # Desired piece order
        order = ["R", "N", "C", "P"]

        cn_numbers = {
            1: "单", 2: "双", 3: "三", 4: "四", 5: "五"
        }

        descriptions = []

        for side in [True, False]:

            side_text = ""

            for piece in order:

                key = piece if side else piece.lower()
                count = self.piece_counts.get(key, 0)

                if count > 0:
                    name = piece_map_etc[key]
                    number = cn_numbers[count]

                    side_text += number + name

            descriptions.append(side_text)

        return "对".join(descriptions)
  
    def get_bucket(self):

        if self.turn_red:
            ur=self.piece_counts['R']
            orr=self.piece_counts['r']
            um=self.piece_counts['N']+self.piece_counts['C']
            om=self.piece_counts['n']+self.piece_counts['c']
        else:
            ur=self.piece_counts['r']
            orr=self.piece_counts['R']
            um=self.piece_counts['n']+self.piece_counts['c']
            om=self.piece_counts['N']+self.piece_counts['C']

        if ur == orr:
            return (
                ur * 8
                + 4 * int(um == om)
                + min((um + om) // 2, 3)
            )
        elif ur == 2 and orr == 1:
            return 24 + int(um + om >= 4)
        elif ur == 1 and orr == 2:
            return 26 + int(um + om >= 4)
        elif ur > 0 and orr == 0:
            return 28 + int(um + om >= 4)
        else:
            return 30 + int(um + om >= 4)
        
    def flip_lr(self):

        ranks = self.fen.split('/')

        self.fen = '/'.join(rank[::-1] for rank in ranks)
        self._to_matrix()
        
    def flip_tb(self):

        ranks = self.fen.split('/')

        self.fen = '/'.join(rank for rank in ranks[::-1])
             
        self._to_matrix()   
        
    def flip_case(self):

        self.fen = ''.join(ch.lower() if ch.isupper() else ch.upper() if ch.islower() else ch for ch in self.fen)

        self._to_matrix()

    def set_red_top(self):

        if not self._is_red_top():
            self.fen = self.fen[::-1]
            
        self._to_matrix()
        
    def set_red_bottom(self):

        if self._is_red_top():
            self.fen = self.fen[::-1]
            
        self._to_matrix()
            
    def _is_red_top(self):
        
        red_king = self.find_king('w')
        black_king = self.find_king('b')

        # Check whether both kings exist
        if red_king is None or black_king is None:
            print("Could not determine (no kings found).")
            return None

        # Compare their row positions
        return red_king[0] < black_king[0]
    
    def print(self):

        for r in self.board:
            print(' '.join(r))

    
    def draw(self, heatmap=None, swot=False): 

        # Board config
        cell_size = 60
        cols, rows = 9, 10
        width = cell_size * cols
        height = cell_size * rows
        bg_color = "white"
        line_color = "black"

        # Piece map: (Unicode code point, color)

        piece_map = {
            'K': (0x1FA60, 'red'),   # 帅
            'A': (0x1FA61, 'red'),   # 仕
            'B': (0x1FA62, 'red'),   # 相
            'N': (0x1FA63, 'red'),   # 马
            'R': (0x1FA64, 'red'),   # 车
            'C': (0x1FA65, 'red'),   # 炮
            'P': (0x1FA66, 'red'),   # 兵

            'k': (0x1FA67, 'black'), # 将
            'a': (0x1FA68, 'black'), # 士
            'b': (0x1FA69, 'black'), # 象
            'n': (0x1FA6A, 'black'), # 马
            'r': (0x1FA6B, 'black'), # 车
            'c': (0x1FA6C, 'black'), # 砲
            'p': (0x1FA6D, 'black'), # 卒
        }

        # Board map

        board_map = [
            (0,3,0xE00A),
            (0,6,0xE00A),
            (8,3,0xE00B),
            (8,6,0xE00B),
            (1,2,0xE009),
            (7,2,0xE009),
            (1,7,0xE009),
            (7,7,0xE009),
            (2,3,0xE009),
            (4,3,0xE009),
            (6,3,0xE009),
            (2,6,0xE009),
            (4,6,0xE009),
            (6,6,0xE009)
        ]
    
        font_path = "BabelStoneXiangqiColour.ttf" 
        font_piece = ImageFont.truetype(font_path, 48)

        # Create blank image
        img = Image.new("RGB", (width, height + cell_size), bg_color)
        draw = ImageDraw.Draw(img)

        if heatmap is not None:
            values = [v for row in heatmap for v in row]
            vmin, vmax = min(values), max(values)
            vmax = max(abs(vmin),vmax)
    
            for r in range(rows):
                for c in range(cols):
                    v = heatmap[r][c]
                    color = _value_to_color(v, vmax)

                    x0 = c * cell_size
                    # y0 = (rows - 1 - r ) * cell_size
                    y0 = r * cell_size
                    x1 = x0 + cell_size
                    y1 = y0 + cell_size

                    draw.rectangle([x0, y0, x1, y1], fill=color, outline="white")

                    txt = f"{v:.2f}"
                    draw.text((x0 + 5, y0 + 5), txt, fill="black")
                        
        # Grid lines
        for i in range(rows):
            y = i * cell_size + cell_size // 2
            draw.line([(cell_size // 2, y), (width - cell_size // 2, y)], fill=line_color, width=3)

        for j in range(cols):
            x = j * cell_size + cell_size // 2
            if j == 0 or j == cols - 1:
                draw.line([(x, cell_size // 2), (x, height - cell_size // 2)], fill=line_color, width=3)
            else:
                draw.line([(x, cell_size // 2), (x, 4.5 * cell_size)], fill=line_color, width=3)
                draw.line([(x, 5.5 * cell_size), (x, height - cell_size // 2)], fill=line_color, width=3)

        # Palace diagonals
        def draw_palace(x0, y0):
            draw.line([(x0, y0), (x0 + 2*cell_size, y0 + 2*cell_size)], fill=line_color, width=2)
            draw.line([(x0 + 2*cell_size, y0), (x0, y0 + 2*cell_size)], fill=line_color, width=2)

        draw_palace(cell_size*3 + cell_size//2, cell_size//2)
        draw_palace(cell_size*3 + cell_size//2, cell_size*7 + cell_size//2)

        # Board stars
        for col, row, codepoint in board_map:
            x = col * cell_size + cell_size // 2
            y = row * cell_size + cell_size // 2

            draw.text((x, y), chr(codepoint), font=font_piece, fill='black', anchor="mm")

        if swot:
            # Find attacking relationships
            protection = self.find_attacking()
        
            # Draw protection arrows first
            for attacker, target in protection.items():

                r, c, piece = attacker

                # find forks
                forks = []
                if len(target) >= 2:
                    new_fork= {
                        "attacker": attacker,
                        "targets": target
                    }
                    print(new_fork)        
                    forks.append(new_fork)

                        
                attacker_x = c * cell_size + cell_size // 2
                attacker_y = r * cell_size + cell_size // 2

                if piece.isupper():
                    arrow_color = 'red'
                else:
                    arrow_color = 'purple'
    
                for rr, cc, target in target:
                    
                    target_x = cc * cell_size + cell_size // 2
                    target_y = rr * cell_size + cell_size // 2

                    draw_arrow(
                        draw,
                        (attacker_x, attacker_y),
                        (target_x, target_y),
                        cell_size,
                        color=arrow_color,
                        width=4
                    )
            
        # Find protection relationships
        protection = self.find_protected_by()

        if swot:
            # Draw protection arrows first
            for target, defenders in protection.items():

                r, c, piece = target

                target_x = c * cell_size + cell_size // 2
                target_y = r * cell_size + cell_size // 2

                if piece.isupper():
                    arrow_color = 'green'
                else:
                    arrow_color = 'blue'
                    
                for rr, cc, defender in defenders:

                    defender_x = cc * cell_size + cell_size // 2
                    defender_y = rr * cell_size + cell_size // 2

                    draw_arrow(
                        draw,
                        (defender_x, defender_y),
                        (target_x, target_y),
                        cell_size,
                        color=arrow_color,
                        width=5
                    )
            
        # Example FEN

        ranks = self.fen.split()[0].split('/')

        # Draw pieces with circle + color
        for row_idx, row in enumerate(ranks):
            col_idx = 0
            for ch in row:
                if ch.isdigit():
                    col_idx += int(ch)
                else:
                    piece_char, color = piece_map.get(ch, ('?', 'gray'))
                    x = col_idx * cell_size + cell_size // 2
                    y = row_idx * cell_size + cell_size // 2

                    # Draw circle
                    radius = cell_size * 0.35
                    bbox = [x - radius, y - radius, x + radius, y + radius]
                    draw.ellipse(bbox, outline=color, fill='white', width=2)

                    # Draw piece text
                    draw.text((x, y), chr(piece_char), font=font_piece, fill=color, anchor="mm")
                               
                    col_idx += 1
            
        unprotected = [
            target
            for target, defenders in protection.items()
            if not defenders
            ]

        for r, c, piece in unprotected:

            x = c * cell_size + cell_size // 2
            y = r * cell_size + cell_size // 2

            radius = cell_size * 0.35

            bbox = [
                x - radius, y - radius,
                x + radius, y + radius
            ]

            if piece.isupper():
                circle_color = 'black'
            else:
                circle_color = 'orange'

            draw.ellipse(
                bbox,
                outline=circle_color,
                width=3
            )
                
        return img

    def draw_new(self,heatmap=True,orientation='h'):
        if heatmap:
            self.set_red_top()
            img1 = self.draw(heatmap=self.influence_sphere()[1])
            self.set_red_bottom()
            img2 = self.draw(heatmap=self.influence_sphere()[0])     
        else:
            self.set_red_top()
            img1 = self.draw()
            self.set_red_bottom()
            img2 = self.draw()

        if orientation=='h':
            # Paste both images side by side
            new_img = Image.new('RGB', (img1.width*2, img1.height))
            new_img.paste(img1, (0, 0))
            new_img.paste(img2, (img1.width, 0))
        else:
            new_img = Image.new('RGB', (img1.width, img1.height*2))
            new_img.paste(img1, (0, 0))
            new_img.paste(img2, (0, img1.height))

        #display(new_img)      
        return new_img

    def find_king(self, side):
        king = 'K' if side == 'w'  else 'k'

        for r in range(10):
            for c in range(9):
                if self.board[r][c] == king:
                    return (r, c)
        return None

    def flying_general(self):

        # mutual relationship
        
        king_w = self.find_king('w')
        king_b = self.find_king('b')

        if king_w is None or king_b is None:
            return False

        r1, c1 = king_w
        r2, c2 = king_b

        return (
            c1 == c2 and
            all(
                self.board[r][c1] == '.'
                for r in range(min(r1, r2) + 1, max(r1, r2))
            )
        )
    
    def is_in_check(self,side):

        attackers = []

        king = self.find_king(side)
        
        if king is None:
            return False

        kr, kc = king

        for rr in range(10):
            for cc in range(9):

                attacker = self.board[rr][cc]

                if attacker == '.':
                    continue

                # Only consider enemy pieces
                if attacker.isupper() == self.turn_red:
                    continue

                # Check whether attacker attacks king
                attacked = self.full_threats(
                    rr, cc
                )

                if (kr, kc) in attacked:
                    attackers.append(
                        (rr, cc, attacker)
                    )

        return attackers


    
    def legal_moves(self, r, c):
        # moves into empty and occupied by enemy
        # need to consider check violation 
        
        piece = self.board[r][c]

        if piece == '.':
            return []

        color = piece.isupper()
        kind = piece.upper()

        attacked = []
        horse_legs = []
        elephant_eyes = []

        def inside(r, c):
             return 0 <= r < 10 and 0 <= c < 9
    
        def add(rr, cc):
            if inside(rr, cc):
                # Include both empty and occupied squares.
                if self.board[rr][cc] == '.':
                    attacked.append((rr, cc))
                elif self.board[rr][cc] != '.' and self.board[rr][cc].isupper() !=color:
                    attacked.append((rr, cc))
                    
        if kind == 'R':
            # Rook: horizontal and vertical.
            for dr, dc in [(1,0), (-1,0), (0,1), (0,-1)]:
                rr, cc = r + dr, c + dc

                while inside(rr, cc):
                    add(rr, cc)

                    if self.board[rr][cc] != '.': # either enemy or friend
                        break

                    rr += dr
                    cc += dc

        elif kind == 'C':
            # Cannon: ordinary movement through empty squares.
            # Capture squares require exactly one screen.
            for dr, dc in [(1,0), (-1,0), (0,1), (0,-1)]:
                rr, cc = r + dr, c + dc

                while inside(rr, cc) and self.board[rr][cc] == '.':
                    add(rr, cc)
                    rr += dr
                    cc += dc

                # First occupied square is the screen.
                if inside(rr, cc):
                    rr += dr
                    cc += dc

                    while inside(rr, cc):
                        if self.board[rr][cc] != '.': # either enemy or friend
                            add(rr, cc)
                            break

                        rr += dr
                        cc += dc

        elif kind == 'N':
            # Horse: leg-blocking rules.
            moves = [
                (-2,-1,-1,0), (-2,1,-1,0),
                (2,-1,1,0), (2,1,1,0),
                (-1,-2,0,-1), (1,-2,0,-1),
                (-1,2,0,1), (1,2,0,1)
            ]

            for dr, dc, lr, lc in moves:
                leg_r, leg_c = r + lr, c + lc

                if inside(leg_r, leg_c): 
                    if self.board[leg_r][leg_c] == '.':
                        add(r + dr, c + dc)
                    else:
                        horse_legs.append(self.board[leg_r][leg_c])

        elif kind == 'B':
            # Elephant: eye-blocking rules.
            for dr, dc in [(-2,-2), (-2,2), (2,-2), (2,2)]:
                er, ec = r + dr // 2, c + dc // 2
                rr, cc = r + dr, c + dc

                # Elephant cannot cross the river.
                if self._is_red_top():
                    if color and rr > 4:
                        continue
                    if not color and rr < 5:
                        continue
                else:
                    if color and rr < 5:
                        continue
                    if not color and rr > 4:
                        continue

                if inside(rr, cc):
                    if self.board[er][ec] == '.':
                        add(rr, cc)
                    else:
                        elephant_eyes.append(self.board[er][ec])

        elif kind == 'A':
            # Advisor: one diagonal step inside palace.
            for dr, dc in [(-1,-1), (-1,1), (1,-1), (1,1)]:
                rr, cc = r + dr, c + dc

                if inside(rr, cc) and 3 <= cc <= 5:
                    if self._is_red_top():
                        if color and 0 <= rr <= 2:
                            add(rr, cc)
                        elif not color and 7 <= rr <= 9:
                            add(rr, cc)
                    else:
                        if color and 7 <= rr <= 9:
                            add(rr, cc)
                        elif not color and 0 <= rr <= 2:
                            add(rr, cc)

        elif kind == 'K':
            # King: one orthogonal step inside palace.
            for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
                rr, cc = r + dr, c + dc

                if inside(rr, cc) and 3 <= cc <= 5:
                    if self._is_red_top():
                        if color and 0 <= rr <= 2:
                            add(rr, cc)
                        elif not color and 7 <= rr <= 9:
                            add(rr, cc)
                    else:
                        if color and 7 <= rr <= 9:
                            add(rr, cc)
                        elif not color and 0 <= rr <= 2:
                            add(rr, cc)

        elif kind == 'P':
            # Pawn
            if self._is_red_top():
                forward = 1 if color else -1

                add(r + forward, c)

                # After crossing river, pawn can move sideways.
                crossed = r >= 5 if color else r <= 4

                if crossed:
                    add(r, c - 1)
                    add(r, c + 1)
            else:
                forward = -1 if color else 1

                add(r + forward, c)

                # After crossing river, pawn can move sideways.
                crossed = r <= 4 if color else r >= 5

                if crossed:
                    add(r, c - 1)
                    add(r, c + 1)

        return attacked


    def full_threats(self, r, c):
        # returns: list of tuples
        # difference to all_moves()
        # cannon behaviour including empty beyond screen

        piece = self.board[r][c]

        if piece == '.':
            return []

        color = piece.isupper()
        kind = piece.upper()

        attacked = []

        def inside(r, c):
             return 0 <= r < 10 and 0 <= c < 9
    
        def add(rr, cc):
            if inside(rr, cc):
                # Include both empty and occupied squares.
                attacked.append((rr, cc))

        if kind == 'R':
            # Rook: horizontal and vertical.
            for dr, dc in [(1,0), (-1,0), (0,1), (0,-1)]:
                rr, cc = r + dr, c + dc

                while inside(rr, cc):
                    add(rr, cc)

                    if self.board[rr][cc] != '.':
                        break

                    rr += dr
                    cc += dc

        elif kind == 'C':
            # Cannon: ordinary movement through empty squares.
            # Capture squares require exactly one screen.
            for dr, dc in [(1,0), (-1,0), (0,1), (0,-1)]:
                rr, cc = r + dr, c + dc

                while inside(rr, cc) and self.board[rr][cc] == '.':
                    rr += dr
                    cc += dc

                # First occupied square is the screen.
                if inside(rr, cc):
                    rr += dr
                    cc += dc

                    while inside(rr, cc):
                        add(rr, cc)
                        if self.board[rr][cc] != '.':               
                            break

                        rr += dr
                        cc += dc

        elif kind == 'N':
            # Horse: leg-blocking rules.
            moves = [
                (-2,-1,-1,0), (-2,1,-1,0),
                (2,-1,1,0), (2,1,1,0),
                (-1,-2,0,-1), (1,-2,0,-1),
                (-1,2,0,1), (1,2,0,1)
            ]

            for dr, dc, lr, lc in moves:
                leg_r, leg_c = r + lr, c + lc

                if inside(leg_r, leg_c) and self.board[leg_r][leg_c] == '.':
                    add(r + dr, c + dc)

        elif kind == 'B':
            # Elephant: eye-blocking rules.
            for dr, dc in [(-2,-2), (-2,2), (2,-2), (2,2)]:
                er, ec = r + dr // 2, c + dc // 2
                rr, cc = r + dr, c + dc

                # Elephant cannot cross the river.
                if self._is_red_top():
                    if color and rr > 4:
                        continue
                    if not color and rr < 5:
                        continue
                else:
                    if color and rr < 5:
                        continue
                    if not color and rr > 4:
                        continue

                if inside(rr, cc) and self.board[er][ec] == '.':
                    add(rr, cc)

        elif kind == 'A':
            # Advisor: one diagonal step inside palace.
            for dr, dc in [(-1,-1), (-1,1), (1,-1), (1,1)]:
                rr, cc = r + dr, c + dc

                if inside(rr, cc) and 3 <= cc <= 5:
                    if self._is_red_top():
                        if color and 0 <= rr <= 2:
                            add(rr, cc)
                        elif not color and 7 <= rr <= 9:
                            add(rr, cc)
                    else:
                        if color and 7 <= rr <= 9:
                            add(rr, cc)
                        elif not color and 0 <= rr <= 2:
                            add(rr, cc)

        elif kind == 'K':
            # King: one orthogonal step inside palace.
            for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
                rr, cc = r + dr, c + dc

                if inside(rr, cc) and 3 <= cc <= 5:
                    if self._is_red_top():
                        if color and 0 <= rr <= 2:
                            add(rr, cc)
                        elif not color and 7 <= rr <= 9 :
                            add(rr, cc)
                    else:
                        if color and 7 <= rr <= 9:
                            add(rr, cc)
                        elif not color and 0 <= rr <= 2:
                            add(rr, cc)

        elif kind == 'P':
            # Pawn.
            if self._is_red_top():
                forward = 1 if color else -1

                add(r + forward, c)

                # After crossing river, pawn can move sideways.
                crossed = r >= 5 if color else r <= 4

                if crossed:
                    add(r, c - 1)
                    add(r, c + 1)
            else:
                forward = -1 if color else 1

                add(r + forward, c)

                # After crossing river, pawn can move sideways.
                crossed = r <= 4 if color else r >= 5

                if crossed:
                    add(r, c - 1)
                    add(r, c + 1)

        return attacked

    def influence_sphere(self):

        white = [[0] * 9 for _ in range(10)]
        black = [[0] * 9 for _ in range(10)]

        for r in range(10):
            for c in range(9):

                piece = self.board[r][c]

                if piece == '.':
                    continue
                elif piece.isupper():
                    moves = self.full_threats(r, c)
                    for rr, cc in moves:
                        white[rr][cc] += 1
                else:
                    moves = self.full_threats(r, c)
                    for rr, cc in moves:
                        black[rr][cc] -= 1

        sphere = [
            [white[r][c] + black[r][c] for c in range(9)]
            for r in range(10)
        ]

        return white,black,sphere
                     

    def find_attacking(self):

        attacking = {}

        for r in range(10):
            for c in range(9):

                piece = self.board[r][c]

                if piece == '.':
                    continue

                moves = self.full_threats(r, c)

                attacked= []

                for rr, cc in moves:

                    target = self.board[rr][cc]

                    if target == '.':
                        continue

                    if target.isupper() != piece.isupper():
                        attacked.append((rr, cc, target))

                if attacked:
                    attacking[(r, c, piece)] = attacked

        return attacking

    def find_protected_by(self):

        protection = {}

        for r in range(10):
            for c in range(9):

                piece = self.board[r][c]

                if piece == '.' or piece.upper() =='K':
                    continue

                # Find pieces that protect this piece
                protection[(r, c, piece)] = []

                for rr in range(10):
                    for cc in range(9):

                        defender = self.board[rr][cc]

                        if defender == '.':
                            continue

                        # Only consider friendly pieces
                        if defender.isupper() != piece.isupper():
                            continue

                        # Check whether defender attacks target
                        attacked = self.full_threats(
                            rr, cc
                        )

                        if (r, c) in attacked:
                            protection[(r, c, piece)].append(
                                (rr, cc, defender)
                            )

        return protection

