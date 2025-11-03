import random
import time
from abc import ABC, abstractmethod
from typing import Tuple
from nmm.players import Player
from nmm.boards import Board
from nmm.dtypes import PlayerState
from nmm.players import AIPlayer
from typing import Union


class RandomAgent(AIPlayer):
   # RandomAgent class represents a basic AI player that makes random moves.
   def play(self, board: Board, state: PlayerState) -> Tuple[int, int, int]:
       # Depending on the current game state, make a random valid move.
       if state == PlayerState.PLACING:
           # During the placing phase, randomly choose an empty cell.
           return random.choice(board.get_empty_cells())
       elif state == PlayerState.KILLING:
           # During the killing phase, randomly choose an opponent's cell to kill.
           return random.choice(board.get_opponent_cells(self))
       elif state == PlayerState.MOVING:
           # During the moving phase, randomly select a valid move (source and destination).
           moves = board.get_possible_moves(self)
           move = random.choice(moves)
           source, destination = move
           return source, destination
       elif state == PlayerState.FLYING:
           # During the flying phase, randomly choose a source and an empty destination.
           source = random.choice(board.get_my_cells(self))
           destination = random.choice(board.get_empty_cells())
           return source, destination
       return None

class EasyAgent(AIPlayer):
   # EasyAgent class represents a smarter AI player with strategic moves.
   def play(self, board: Board, state: PlayerState) -> Union[Tuple[int, int, int], Tuple[Tuple[int, int, int], Tuple[int, int, int]]]:
       # Get the opponent's player name.
       self.OPPONENT = board.get_opponent(self)
       if state == PlayerState.PLACING:
           # Handle the placing phase.
           return self._handle_placing(board)
       elif state == PlayerState.KILLING:
           # Handle the killing phase.
           return self._handle_killing(board)
       elif state == PlayerState.MOVING:
           # Handle the moving phase.
           return self._handle_moving(board)
       elif state == PlayerState.FLYING:
           # Handle the flying phase.
           return self._handle_flying(board)
       else:
           # If the state is not recognized, return None.
           return None
   def _handle_placing(self, board: Board) -> Tuple[int, int, int]:
       # Handle the placing phase of the game.
       if len(board.get_my_ready_pieces(self)) == 0:
           # If there are no more pieces to place, exit early.
           print("DEBUG: No pieces left to place for AI.")
           return None
       # Get all empty cells on the board.
       empty_cells = board.get_empty_cells()
       # Get all cells currently occupied by the AI.
       ai_cells = board.get_my_cells(self)
       print(f"DEBUG: Empty cells available: {empty_cells}")
       if empty_cells:
           # Check if placing in a cell will form a mill.
           for cell in empty_cells:
               board_clone = board.clone()  # Clone the board to simulate the move.
               board_clone.place(cell.index, self)
               if self._forms_mill(cell, board_clone, self):
                   # If forming a mill, prioritize this move.
                   print(f"DEBUG: AI prioritizes forming a mill by placing at {cell.index}")
                   return cell.index
           # Block opponent's mills if possible.
           for cell in empty_cells:
               board_clone = board.clone()  # Clone the board to simulate the move.
               board_clone.place(cell.index, self.OPPONENT)
               if self._forms_mill(cell, board_clone, self.OPPONENT):
                   # If blocking an opponent's mill, prioritize this move.
                   print(f"DEBUG: AI blocks opponent's mill by placing at {cell.index}")
                   return cell.index
           # If no mills can be formed or blocked, place near existing AI pieces.
           for cell in empty_cells:
               if any(neighbor in ai_cells for neighbor in cell.neighbors.values()):
                   # Place strategically near AI pieces for future mill formation.
                   print(f"DEBUG: AI places near its piece at {cell.index} for a future mill.")
                   return cell.index
           # Random fallback if no strategic moves are found.
           chosen_cell = random.choice(empty_cells)
           print(f"DEBUG: AI places piece randomly at {chosen_cell.index}")
           return chosen_cell.index
       # If no empty cells are available, return None.
       print("DEBUG: No valid empty cells found.")
       return None
   def _handle_killing(self, board: Board) -> Tuple[int, int, int]:
       # Handle the killing phase of the game.
       opponent_cells = board.get_opponent_cells(self)  # Get all opponent's cells.
       if opponent_cells:
           # Prioritize killing pieces that are not part of a mill.
           removable_cells = [cell for cell in opponent_cells if not self._is_part_of_mill(cell, board)]
           if removable_cells:
               # Randomly choose a removable piece to kill.
               chosen_cell = random.choice(removable_cells)
               print(f"DEBUG: AI removes opponent's piece at {chosen_cell.index}")
               return chosen_cell.index
           # If all opponent pieces are in mills, remove a random piece.
           chosen_cell = random.choice(opponent_cells)
           print(f"DEBUG: All opponent pieces are in mills. Removing piece at {chosen_cell.index}")
           return chosen_cell.index
       # If no opponent pieces are available to kill, return None.
       print("DEBUG: No opponent pieces to kill.")
       return None
   def _handle_moving(self, board: Board) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
       # Handle the moving phase of the game.
       my_cells = board.get_my_cells(self)  # All cells occupied by AI.
       if not my_cells:
           # If no cells are occupied by AI, exit early.
           print("DEBUG: No cells occupied by AI. Cannot move.")
           return None
       # Step 1: Prioritize moves that form mills.
       for from_cell in my_cells:
           for to_cell in from_cell.neighbors.values():
               if to_cell and to_cell.is_empty:
                   board_clone = board.clone()  # Clone the board to simulate the move.
                   board_clone.move(from_cell.index, to_cell.index)
                   if self._forms_mill(to_cell, board_clone, self):
                       # If forming a mill, prioritize this move.
                       print(f"DEBUG: AI moves piece from {from_cell.index} to {to_cell.index} to form a mill.")
                       return from_cell.index, to_cell.index
       # Step 2: Block opponent's potential mills.
       opponent_cells = board.get_opponent_cells(self)
       for from_cell in my_cells:
           for to_cell in from_cell.neighbors.values():
               if to_cell and to_cell.is_empty:
                   board_clone = board.clone()  # Clone the board to simulate the move.
                   board_clone.move(from_cell.index, to_cell.index)
                   if any(self._forms_mill(opponent_cell, board_clone, self.OPPONENT) for opponent_cell in opponent_cells):
                       # If blocking an opponent's mill, prioritize this move.
                       print(f"DEBUG: AI moves piece from {from_cell.index} to {to_cell.index} to block opponent's mill.")
                       return from_cell.index, to_cell.index
       # Step 3: Increase flexibility by moving towards open spaces.
       empty_cells = board.get_empty_cells()
       for from_cell in my_cells:
           for to_cell in from_cell.neighbors.values():
               if to_cell and to_cell.is_empty:
                   # Favor moves that create new mill opportunities.
                   if any(neighbor in empty_cells for neighbor in to_cell.neighbors.values()):
                       print(f"DEBUG: AI moves piece from {from_cell.index} to {to_cell.index} for strategic positioning.")
                       return from_cell.index, to_cell.index
       # Step 4: Fallback to the first available valid move.
       for from_cell in my_cells:
           for to_cell in from_cell.neighbors.values():
               if to_cell and to_cell.is_empty:
                   print(f"DEBUG: AI moves piece from {from_cell.index} to {to_cell.index} as fallback.")
                   return from_cell.index, to_cell.index
       # If no valid moves are found, return None.
       print("DEBUG: No valid moves found in moving phase.")
       return None
   def _handle_flying(self, board: Board) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
       my_cells = board.get_my_cells(self)  # All AI-occupied cells.
       empty_cells = board.get_empty_cells()  # All empty cells.
       # Step 1: Prioritize forming a mill.
       for from_cell in my_cells:
           for to_cell in empty_cells:
               board_clone = board.clone()
               board_clone.fly(from_cell.index, to_cell.index)
               if self._forms_mill(to_cell, board_clone, self):
                   print(f"DEBUG: AI flies piece from {from_cell.index} to {to_cell.index} to form a mill.")
                   return from_cell.index, to_cell.index
       # Step 2: Block opponent's potential mills.
       opponent_cells = board.get_opponent_cells(self)
       for from_cell in my_cells:
           for to_cell in empty_cells:
               board_clone = board.clone()
               board_clone.fly(from_cell.index, to_cell.index)
               if any(
                   self._forms_mill(opponent_cell, board_clone, self.OPPONENT)
                   for opponent_cell in opponent_cells
               ):
                   print(f"DEBUG: AI flies piece from {from_cell.index} to {to_cell.index} to block opponent's mill.")
                   return from_cell.index, to_cell.index
       # Step 3: Spread out pieces for flexibility.
       for from_cell in my_cells:
           for to_cell in empty_cells:
               # Favor moves that create flexibility for future mills.
               if any(neighbor in board.get_empty_cells() for neighbor in to_cell.neighbors.values()):
                   print(f"DEBUG: AI flies piece from {from_cell.index} to {to_cell.index} for strategic positioning.")
                   return from_cell.index, to_cell.index
       # Step 4: Fallback to the first valid flying move.
       for from_cell in my_cells:
           for to_cell in empty_cells:
               print(f"DEBUG: AI flies piece from {from_cell.index} to {to_cell.index} as a fallback.")
               return from_cell.index, to_cell.index
       # If no valid flying moves are found, return None.
       print("DEBUG: No valid flying moves found.")
       return None

   def _forms_mill(self, cell, board: Board, player: str) -> bool:
       # Check if placing a piece in a given cell forms a mill.
       for mill in board.mills:
           if cell in mill.cells and mill.owner == player:
               return True
       return False
   def _is_part_of_mill(self, cell, board: Board) -> bool:
       # Check if a cell is part of a mill.
       for mill in board.mills:
           if cell in mill.cells:
               return True
       return False


class HardAgent(AIPlayer):
    def play(self, board:Board, state:PlayerState) -> Tuple[int, int, int]:
        ### >>> YOUR CODE HERE <<< ###
        return None