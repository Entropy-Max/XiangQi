from Xiangqi.common import *
from Xiangqi.FEN import FEN
import re

def DPXQ(binit,movelist):
 
    # (0,0) 左红车

    #         file
    #         0  1  2  3  4  5  6  7  8  
    # rank 9  r  n  b  a  k  a  b  n  r   
    # rank 8  .  .  .  .  .  .  .  .  .  
    # rank 7  .  c  .  .  .  .  .  c  .
    # rank 6  p  .  p  .  p  .  p  .  p  
    # rank 5  .  .  .  .  .  .  .  .  . 
    # rank 4  .  .  .  .  .  .  .  .  .  
    # rank 3  P  .  P  .  P  .  P  .  P  
    # rank 2  .  C  .  .  .  .  .  C  . 
    # rank 1  .  .  .  .  .  .  .  .  .   
    # rank 0  R  N  B  A  K  A  B  N  R

    pieces='rnbakabnrccpppppRNBAKABNRCCPPPPP'

    # Split into 2-digit positions
    positions = [binit[i:i+2] for i in range(0, len(binit), 2)]

    # Create 10 x 9 empty matrix
    board = [['.' for _ in range(9)] for _ in range(10)]

    # Put pieces at each occupied position
    for piece, pos in zip(pieces,positions):    
        file = int(pos[0])
        rank = int(pos[1])
        board[9 - rank][file] = piece # [row][column]

    # Print
    # print('   ' + ' '.join(str(f) for f in range(9)))

    # for rank, row in zip(range(9, -1, -1), board):
    #   print(f'{rank}: ' + ' '.join(row))

    # Every move = 4 digits  
    # from_file from_rank to_file to_rank  

    # (0,0) 右黑车

    #         file
    #         0  1  2  3  4  5  6  7  8  
    #         a  b  c  d  e  f  g  h  i
    # rank 0  r  n  b  a  k  a  b  n  r   
    # rank 1  .  .  .  .  .  .  .  .  .  
    # rank 2  .  c  .  .  .  .  .  c  .
    # rank 3  p  .  p  .  p  .  p  .  p  
    # rank 4  .  .  .  .  .  .  .  .  . 
    # rank 5  .  .  .  .  .  .  .  .  .  
    # rank 6  P  .  P  .  P  .  P  .  P  
    # rank 7  .  C  .  .  .  .  .  C  . 
    # rank 8  .  .  .  .  .  .  .  .  .   
    # rank 9  R  N  B  A  K  A  B  N  R

    files = "abcdefghi"

    moves = [
        movelist[i:i+4]
        for i in range(0, len(movelist), 4)
    ]

    uci_moves = []

    for move in moves:
        from_file, from_rank, to_file, to_rank = map(int, move)

        #piece = board[from_rank][from_file]
        #print(piece)

        uci = (
            files[from_file] + str(10-from_rank) +
            files[to_file]   + str(10-to_rank)
        )

        uci_moves.append(uci)

    return uci_moves
    

class PGN(FEN):

    def __init__(self,start_fen,pgn, notation=10):
        super().__init__(start_fen)
        self.moves = pgn
        self.notation = notation
        self.movesCHN=[]
        self.piece_counts = {}
        self.piece_moves = {}
        # self.apply_moves()

    # UCI moves

    @staticmethod
    def _parse_move(self,move):
        # 10 abcdefghi (0,0)
        # 9
        # ...
        # 2
        # 1  abcdefghi

        # need to consider multiple pieces in the same file 

        if not(len(move) in (4,5,6)):
            raise ValueError("Parse move: length of move must be 4!")

        if self.notation==10:
            m = re.fullmatch(r"([a-i])(10|[1-9])([a-i])(10|[1-9])", move)
        elif self.notation==9:
            m = re.fullmatch(r"([a-i])([0-9])([a-i])([0-9])", move)
        if not m:
            raise ValueError("Parse move: Check Regular Expressions!")

        sx = ord(m.group(1)) - ord("a")
        sy = self.notation - int(m.group(2))
        tx = ord(m.group(3)) - ord("a")
        ty = self.notation - int(m.group(4))

        return sx,sy,tx,ty

    def is_capture(self,move) :   

        sx,sy,tx,ty = self._parse_move(self,move)
     
        mover = self.board[sy][sx]
        target = self.board[ty][tx]

        if mover == ".":
            return f'**{self.turn_red}**no piece**'

        if target != ".":
            return True
         
    def is_check(self,move) :   

        sx,sy,tx,ty = self._parse_move(self,move)
     
        mover = self.board[sy][sx]
        target = self.board[ty][tx]

        if mover == ".":
            return f'**{self.turn_red}**no piece**'

        if target.upper()  == "K":
            return True
        else:
            return False 

    def any_threat(fen_string,legal_moves):
        
        results= fen_string.split (' ')
        fen_string=results[0]
        turn=results[1]
        if turn=='w':
            turn='b'
        elif turn=='b':
            turn='w'

        threat_fen=FEN(fen_string+' ' +turn)

        for each in legal_moves:
            captured = self.is_capture(each)
            checked = self.is_check(each)
            out, out_fen = mo.apply_move(each)
            if captured or checked: print(out,captured or "",checked or "")
  
         
    def _apply_move(self, sx,sy,tx,ty):

        piece = self.board[sy][sx]

        if piece == ".":
            return f'**{self.turn_red}**no piece**'

        is_red = piece.isupper()
        name = piece_map_etc[piece]

        # Find same piece in the same file
        same = []

        for r in range(len(self.board)):
            if r != sy and self.board[r][sx] == piece:
                same.append(r)
                
        if same:
            # Red pieces: uppercase, Red moves toward decreasing row
            if piece.isupper():
                front_rear = "前" if sy < same[0] else "后"
            # Black pieces: lowercase, Black moves toward increasing row
            else:
                front_rear = "前" if sy > same[0] else "后"

        start_file = numerals_etc(9-sx) if is_red else str(sx+1)
        end_file = numerals_etc(9-tx)if is_red else str(tx+1)

        dx = tx - sx
        dy = ty - sy

        out_text = ""

        if piece.upper() in ["N","B","A"]:  # Knight, Elephant, Advisor
            # Always show starting file + direction + target file
            direction = "进" if (dy < 0 and is_red) or (dy > 0 and not is_red) else "退"
            if same:
                out_text = f"{front_rear}{name}{direction}{end_file}"
            else:
                out_text = f"{name}{start_file}{direction}{end_file}"
        else:  # Rook, Cannon, Pawn, King
            if sx == tx:  # vertical
                if is_red:
                    direction = "进" if ty < sy else "退"
                else:
                    direction = "进" if ty > sy else "退"
                steps = abs(ty - sy)
                if is_red: steps = numerals_etc(steps)
                if same:
                    out_text = f"{front_rear}{name}{direction}{steps}"
                else:
                    out_text = f"{name}{start_file}{direction}{steps}"
            elif sy == ty:  # horizontal
                if same:
                    out_text = f"{front_rear}{name}平{end_file}"
                else:
                    out_text = f"{name}{start_file}平{end_file}"
            else:  # uncommon diagonal (King in palace)
                if is_red:
                    direction = "进" if ty < sy else "退"
                else:
                    direction = "进" if ty > sy else "退"
                out_text = f"{name}{start_file}{direction}{end_file}"

        # Update board
        self.board[sy][sx] = "."
        self.board[ty][tx] = piece

        self._from_matrix()
     
        if self.turn_red:
            self.fen = self.fen + ' b'
        else:
            self.fen = self.fen + ' w'

        # Alternate side
        self.turn_red = not self.turn_red

        return out_text, self.fen

    def apply_move(self,move):

        self.movesCHN = []

        try:
            sx,sy,tx,ty = self._parse_move(self,move)
            out_text,fen = self._apply_move(sx,sy,tx,ty)

        except Exception as e:
            print(e)
            self.turn_red = not self.turn_red

        return out_text,fen
             
    def apply_moves(self):

        self.movesCHN = []

        for mv in self.moves:
            try:
                sx,sy,tx,ty = self._parse_move(self,mv)
                out_text,fen = self._apply_move(sx,sy,tx,ty)
                self.movesCHN.append(out_text)
                self.fens.append(fen)

            except Exception as e:
                print(e)
                self.movesCHN.append('****')
                self.turn_red = not self.turn_red
                continue

    def animation(self):

        # .gif
        frames=[]
        for i, fen in enumerate(self.fens):
            img = FEN(fen).draw()
            frames.append(img)

        import glob

        # save as gif
        frames[0].save(
            "animation.gif",
            save_all=True,
            append_images=frames[1:],
            duration=2000,   # milliseconds per frame (0.5s)
            loop=0          # loop forever
        )

        moves = self.movesCHN

        # Audio
        from gtts import gTTS
        from moviepy.editor import AudioFileClip,VideoFileClip, concatenate_audioclips, CompositeAudioClip, AudioClip
        import numpy as np

        unique_moves = list(set(moves))

        voice_lib = {}
        for move in unique_moves:
            tts_file = f"{move}.mp3"
            tts = gTTS(text=move, lang='zh')
            tts.save(tts_file)
            voice_lib[move] = tts_file


        desired_duration = 2

        audio_clips = []

        for move in moves:
            tts_clip = AudioFileClip(voice_lib[move])

            if tts_clip.duration < desired_duration:
                remaining = desired_duration - tts_clip.duration
                silent_bg = AudioClip(lambda t: np.array([0.0]), duration=remaining)
                tts_clip = concatenate_audioclips([tts_clip, silent_bg]).set_duration(2)
            audio_clips.append(tts_clip)

        combined_audio = concatenate_audioclips(audio_clips)

        # combine audio and video

        clip = VideoFileClip("animation.gif")
        clip = clip.set_audio(combined_audio.set_start(0.3))
        clip.write_videofile("final_with_voice.mp4", codec="libx264", audio_codec="aac", fps=24)

        # subtitles
        
        filename="subtitles.srt"
        with open(filename, "w", encoding="utf-8-sig") as f:
            for i, text in enumerate(self.movesCHN):
                start_seconds = i * 2
                end_seconds = start_seconds + 2

                start_h = start_seconds // 3600
                start_m = (start_seconds % 3600) // 60
                start_s = start_seconds % 60

                end_h = end_seconds // 3600
                end_m = (end_seconds % 3600) // 60
                end_s = end_seconds % 60

                f.write(f"{i+1}\n")
                f.write(f"{start_h:02}:{start_m:02}:{start_s:02},000 --> {end_h:02}:{end_m:02}:{end_s:02},000\n")
                f.write(f"{text}\n\n")

        import os
        os.system("ffmpeg -y -i final_with_voice.mp4 -vf subtitles=subtitles.srt output.mp4")
        
