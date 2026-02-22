"""
Warp is the static part, weft is the part that can move.

There is a 3-step process:
	1. the base line for the warp is printed
	2. the weft is printed
	3. the triangles to capture the weft are printed

The first part of the warp looks like (assuming the head is already at the
start position):

	G1                       E0
                                                         Relative
																												 motions       Feedrate
																												 --------      --------
	G1 F600  X50    Y42 Z0.5 E1.859403  ;hold down      -> X 24           600
	G1 F1200 X130   Y42 Z0.5 E8.057414  ;warp line      -> X 80          1200
	G1 F600  X154   Y42 Z0.5 E9.916817  ;hold down      -> X 24           600
	G1                       E9.516817  ;retract        -> E-0.4          600
	G1 F2000 X166.8 Y42 Z0.5            ;end pos        -> X 12.8        2000
	G1                       E9.916817  ;unretract      -> E 0.4         2000
	G1                       E9.516817  ;retract        -> E-0.4         2000
	G1 F3000 X154   Y46 Z0.5            ;next start pos -> X-12.8 Y 4    3000
	G1                       E9.916817  ;unretract      -> E 0.4         3000

Each move extrudes .0774751 mm of filament per mm of travel = 1.859402 mm^3.


Weft:
	Starts with z=0.5

	G1                     E197.936349  ;retract
	G1 F2000 X52 Y144 Z0.2              ;drop by -.3
	G1                     E198.336349  ;unretract
	G1 F200  X52 Y132 Z0.2 E199.266050  ;hold down, move Y by 12
	G1 F400  X52 Y120 Z1.5 E200.201192  ;rise by 1.3, move Y by 12
	G1 F600  X52 Y40  Z1.5 E203.580177  ;weft line, move Y by 80
	G1 F200  X52 Y28  Z0.2 E204.515318  ;sink by -1.3, move Y by 12
	G1 F200  X52 Y16  Z0.5 E205.445310  ;undrop by .3, move Y by 12
	G1                     E205.045310  ;retract
	G1 F2000 X56 Y16  Z0.5              ;next start, move X by 4
	G1                     E205.445310  ;unretract

Each weft line (the long Y movement) extrudes .042237 mm = 0.101369 mm^3 of filament per mm of
travel. The other lines extrude the same amount as during the warp.

Triangles:

	G1                        E340.115582 ;retract by 0.4
	G1 F100  X50.8   Y42 Z0.5             ;drop by 2 from 2.5 to 0.5
	G1                        E340.515582 ;unretract by 0.4
	G1 F100  X52     Y42 Z2.5 E340.600348 ;rise by 2 and move X by 1.2
	G1 F200  X53.68  Y42 Z0.5 E340.695276 ;drop by 2 and move X by 1.68
	G1                        E340.295276 ;retract by 0.4
	G1 F2000 X53.68 Y42 Z2.5              ;rise to 2.5
	G1                        E340.695276 ;unretract by 0.4
	G1                        E340.295276 ;retract by 0.4
	G1 F2000 X54.8  Y42 Z2.5              ;move to next start
	G1                        E340.695276 ;unretract by 0.4

Every triangle move extrudes .036343 mm = 0.087223 mm^3 of filament per mm of travel.
Retractions/unretractions are 0.4mm.

"""

class PrintHead:
	def __init__(self, x=0, y=0, z=0, e=0, extrude_per_mm=0.0774751):
		self.x, self.y, self.z, self.e = x, y, z, e
		self.extrude_per_mm = extrude_per_mm

	def _move(self, x=0, y=0, z=0, f=None, absolute=False):
		"""Utility function: return code fragment for a relative (default) or
		absolute move."""
		cmd = []
		if f is not None:
			cmd.append(f'F{f}')
		if x is not None:
			if absolute: self.x = x
			else:        self.x += x
			cmd.append(f'X{self.x:.6f}')
		if y is not None:
			if absolute: self.y = y
			else:        self.y += y
			cmd.append(f'Y{self.y:.6f}')
		if z is not None:
			if absolute: self.z = z
			else:        self.z += z
			cmd.append(f'Z{self.z:.6f}')
		return cmd


	def move(self, x=0, y=0, z=0, f=None, absolute=False):
		"""Make a relative move from the current position."""
		return ' '.join(['G0'] + self._move(x,y,z,f,absolute))


	def moveE(self, x=0, y=0, z=0, f=None, absolute=False):
		"""Make a relative move from the current position, extruding filament along
		the way according to the distance and extrude_per_mm."""
		dist = (x**2+y**2+z**2)**.5
		self.e += self.extrude_per_mm * dist
		cmd = ['G1'] + self._move(x,y,z,f,absolute)
		cmd.append(f'E{self.e:.6f}')
		return ' '.join(cmd)


	def extrude(self, e, f=None, absolute=False):
		"""Make a non-moving extrusion (e.g., retraction)."""
		if absolute: self.e = e
		else:        self.e += e
		return f'G1 E{self.e:.6f}' + (f' F{f}' if f else '')


def gen_warp(head, start_x, start_y, start_z,
						 hold_down_len=24, warp_len=80, num_warps=20, y_spacing=4,
						 ext_amt=0.0774751, retract_amt=0.4, start_offset_dist=12):

	head.extrude_per_mm = ext_amt

	out = [
		'; ====== Start warp lines phase 1 ======',
		head.extrude(-retract_amt),                                 # Retract
		head.move(start_x, start_y, start_z, f=600, absolute=True), # Move to start loc
	]

	#Multiplier to switch directions
	d = 1

	for i in range(num_warps):
		out.extend([
			f'; Warp line {i} ------',
			head.extrude(retract_amt),                              # Unretract
			head.moveE(x=hold_down_len*d, f=600),                   # First hold-down
			head.moveE(x=warp_len*d, f=1200),                       # Main warp line
			head.moveE(hold_down_len*d, f=600),                     # Second hold-down

			head.extrude(-retract_amt),                             # Retract
			head.move(x=start_offset_dist*d, f=2000),               # Move to end position
			head.extrude(retract_amt),                              # Unretract

		])

		#Don't add the move to the last line
		if i+1 < num_warps:
			out.extend([
				head.extrude(-retract_amt),                             # Retract
				head.move(x=-start_offset_dist*d, y=y_spacing, f=3000), # Move to start of next line
				head.extrude(retract_amt),                              # Unretract
			])

		#Now flip direction so we go the other way on the next loop
		d *= -1

	return out


def gen_weft(head, start_x, start_y, start_z, num_wefts=20, hold_down_len=12,
						 weft_len=80, x_spacing=4, z_drop=0.3, z_offset=1.3,
						 ext_amt=0.0774751, retract_amt=0.4, start_offset_dist=12):

	head.extrude_per_mm = ext_amt

	out = [
		'; ====== Start weft lines ======',
		head.extrude(-retract_amt),                                 # Retract
		head.move(start_x, start_y, start_z, f=600, absolute=True), # Move to start position
		head.extrude(retract_amt),                                  # Unretract
	]

	#Multiplier to switch directions
	d = -1

	for i in range(num_wefts):
		out.extend([
			f'; Weft line {i} ------',
			head.extrude(-retract_amt),                        # Retract
			head.move(z=-z_drop, f=2000),                      # Drop to adhere
			head.extrude(retract_amt),                         # Unretract
			head.moveE(y=hold_down_len*d, f=200),              # Draw low
			head.moveE(y=hold_down_len*d, z=z_offset, f=400),  # Low->high
			head.moveE(y=weft_len*d, f=600),                   # Draw weft
			head.moveE(y=hold_down_len*d, z=-z_offset, f=200), # Draw high->low
			head.moveE(y=hold_down_len*d, z=z_drop, f=200),    # Undrop, draw final hold-down
		])

		#Don't add the move to the last line
		if i+1 < num_wefts:
			out.extend([
				head.extrude(-retract_amt), # Retract
				head.move(x=4, f=2000),     # Move to next start location
				head.extrude(retract_amt),  # Unretract
			])

		#Now flip direction so we go the other way on the next loop
		d *= -1

	return out


def gen_warp_triangles(head, start_x, start_y, start_z, num_warps=20,
											 num_wefts=20, warp_spacing=4, rise_dist=1.2, drop_dist=1.68,
											 z_offset=2, ext_amt=0.0363434, retract_amt=0.4,
											 inter_tri_dist=1.12):

	head.extrude_per_mm = ext_amt

	out = [
		'; ====== Start triangles ======',
		head.extrude(-retract_amt),                                 # Retract
		head.move(start_x, start_y, start_z, f=600, absolute=True), # Move to start position
		head.extrude(retract_amt),                                  # Unretract
	]

	# Calculate triangle dimensions to fill the grid spacing with no gaps
	# Each triangle rises to center and drops to next edge
	half_spacing = warp_spacing / 2.0  # Distance to center of cell

	for y in range(num_warps-2):
		for x in range(num_wefts):
			out.extend([
				f'; Triangle {x}, {y} ------',
				head.extrude(-retract_amt),                    # Retract
				head.move(z=-z_offset, f=100),                 # Drop to start
				head.extrude(retract_amt),                     # Unretract
				head.moveE(x=half_spacing, z=z_offset, f=100),   # Rise to center (half of cell)
				head.moveE(x=half_spacing, z=-z_offset, f=200),  # Drop to next edge (other half)
				head.extrude(-retract_amt),                    # Retract
				head.move(z=z_offset, f=2000),                 # Rise for move
			])
			out.append(head.extrude(retract_amt)) # Unretract

		#Jump to start of next warp
		out.extend([
			head.extrude(-retract_amt),                    # Retract
			head.move(x=start_x, y=start_y+warp_spacing*(y+1), z=start_z, f=2000, absolute=True),
			head.extrude(retract_amt),                     # Unretract
		])


	return out


def gen_weave():
	head = PrintHead()
	out = []
	
	# Start G-code for EasyThreed X1 (matching manufacturer format)
	out.extend([
		'M109 S180     ; Heat and wait for temperature (PLA)',
		'G21           ; Metric values',
		'G90           ; Absolute positioning',
		'M82           ; Set extruder to absolute mode',
		'M107          ; Start with fan off',
		'G28 X0 Y0     ; Home X/Y axes',
		'G28 Z0        ; Home Z axis',
		'G1 Z15.0 F6000 ; Move platform down 15mm',
		'G92 E0        ; Zero the extruded length',
		'G1 F200 E3    ; Extrude 3mm of feed stock',
		'G92 E0        ; Zero the extruded length again',
		'G1 F6000      ; Set feed rate',
		'M117 Printing... ; Display message',
		'',
	])
	
	# Scaled down coordinates to fit 100x100x100mm build volume
	# Increased z_offset to 2.0mm and reduced extrusion to prevent fusion
	out.extend(gen_warp(head, start_x=15, start_y=20, start_z=1, hold_down_len=15, warp_len=50, num_warps=13, ext_amt=0.065))
	out.extend(gen_weft(head, start_x=30, start_y=85, start_z=1, num_wefts=14, hold_down_len=8, weft_len=50, z_offset=2.0, ext_amt=0.065))
	# Triangles: z_offset=3.5mm (higher peak to avoid touching weft lines)
	out.extend(gen_warp_triangles(head, start_x=29, start_y=20, start_z=3.5, num_warps=15, num_wefts=14, z_offset=2.5, ext_amt=0.065))
	
	# End G-code (matching manufacturer format)
	out.extend([
		'',
		'M107          ; Fan off',
		';End GCode',
		'M104 S0       ; Extruder heater off',
		'M140 S0       ; Heated bed off',
		'G91           ; Relative positioning',
		'G1 E-1 F300   ; Retract filament',
		'G1 Z+0.5 E-5 X-20 Y-20 F6000 ; Move Z up and retract more',
		'G28 X0 Y0     ; Move X/Y to home',
		'M84           ; Steppers off',
		'G90           ; Absolute positioning',
	])

	return '\n'.join(out)


if __name__ == "__main__":
	import sys
	from pathlib import Path
	
	if not sys.argv[1:]:
		print(f'Usage: {sys.argv[0]} output_filename.gcode')
		sys.exit(0)

	p = Path(sys.argv[1])
	if p.exists():
		print(f"File already exists: {p}", file=sys.stderr)
		sys.exit(-1)

	p.write_text(gen_weave())
