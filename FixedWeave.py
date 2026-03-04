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
						 hold_down_len=5, warp_len=70, num_warps=12, y_spacing=4,
						 ext_amt=0.0774751, retract_amt=0.4, start_offset_dist=8):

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
			head.moveE(hold_down_len*d, f=600),                     # Initial hold-down to ensure adhesion before main line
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
				head.move(x=-start_offset_dist*d, y=y_spacing, f=2000), # Move to start of next line
				head.extrude(retract_amt),                              # Unretract
			])

		#Now flip direction so we go the other way on the next loop
		d *= -1

	return out

def gen_weft(head, start_x, start_y, start_z, num_wefts=15, hold_down_len=5,
						 weft_len=50, x_spacing=4, z_drop=0, z_offset=0.2,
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
			head.moveE(y=hold_down_len*d, f=600),              # Draw low
			head.moveE(y=hold_down_len*d, z=z_offset, f=400),  # Low->high
			head.moveE(y=weft_len*d, f=1200),                   # Draw weft
			head.moveE(y=hold_down_len*d, z=-z_offset, f=600), # Draw high->low
			head.moveE(y=hold_down_len*d, z=z_drop, f=600),    # Undrop, draw final hold-down
		])

		#Don't add the move to the last line
		if i+1 < num_wefts:
			out.extend([
				head.extrude(-retract_amt), # Retract
				head.move(x=x_spacing, f=2000),     # Move to next start location
				head.extrude(retract_amt),  # Unretract
			])

		#Now flip direction so we go the other way on the next loop
		d *= -1

	return out


def gen_test_line(head, start_x, start_y, start_z, length=50, ext_amt=0.0774751, retract_amt=0.4):
	# Simple test line to verify extrusion and dimensions before doing the more complex patterns
	
    head.extrude_per_mm = ext_amt

    out = [
        '; ====== Start test line ======',
        head.extrude(-retract_amt),                                 # Retract
        head.move(start_x, start_y, start_z, f=600, absolute=True), # Move to start position
        head.extrude(retract_amt),                                  # Unretract
    ]

    out.append(head.moveE(x=length, f=100)) # Draw test line

    return out

def gen_warp_triangles(head, start_x, start_y, start_z, num_warps=12,
											 num_wefts=15, warp_spacing=4, rise_dist=1.2, drop_dist=1.68,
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

	for y in range(num_warps):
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


def gen_rectangle(head, start_x, start_y, start_z, width, height, ext_amt=0.0774751, retract_amt=0.4):
    
    head.extrude_per_mm = ext_amt
	
    d = 1 # Direction multiplier for alternating lines (if needed)

    out = [
        '; ====== Start rectangle ======',
        head.extrude(-retract_amt),                                 # Retract		
        head.move(start_x, start_y, start_z, f=2000, absolute=True), # Move to start position
        head.extrude(retract_amt),
    ]

    out.extend([
        head.moveE(x=-width-5, f=500),           # Left side
        head.moveE(y=-height*d, f=500),          # Bottom side
        head.moveE(x=width*d, f=500),            # Right side
        head.moveE(y=height*d+5, f=500),           # Top side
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
	
    
	out.extend(gen_test_line(head, start_x=5, start_y=5, start_z=0.9, length=80))
	out.extend(gen_warp(head, start_x=10, start_y=28, start_z=0.9))
	out.extend(gen_weft(head, start_x=23, start_y=85, start_z=0.9))
	# out.extend(gen_warp_triangles(head, start_x=21.5, start_y=28, start_z=3.1))
	out.extend(gen_rectangle(head, start_x=90, start_y=80, start_z=0.95, width=70, height=60))
	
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
	# if p.exists():
	# 	print(f"File already exists: {p}", file=sys.stderr)
	# 	sys.exit(-1)

	p.write_text(gen_weave())

