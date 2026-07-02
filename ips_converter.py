import sys
import argparse

comment_delim    = ";"
ds_ram_start     = 0x02000000
dsi_ram_start    = 0x02004000
nds_file_offset  = 0x4000


def preprocess_line(line):
	try:
		# Remove comments
		index = line.index(comment_delim)
		line = line[:index]
	except:
		pass
	
	return line.strip()


def preprocess_input(file_data):
	lines = file_data.split("\n")
	lines = [ preprocess_line(line) for line in lines ]
	return lines


def parse_declaration(data, line_no):
	return data.lstrip()


def parse_new_offset(data, line_no):
	try:
		value = int(data, 16)
		# TODO deal with !Raw mode for this
		#assert 0x02000000 < value < 0x02400000
		return value
	except:
		raise ValueError(f"Invalid new offset: {data.strip()} (line {line_no})")


def parse_patch_data(data, line_no):
	patch_bytes = b""
	
	data_tokens = data.split()
	for token in data_tokens:
		mtoken = token
		if mtoken.startswith("0x") or mtoken.startswith("0X"):
			mtoken = mtoken[2:]
		
		try:
			if len(mtoken) == 2:
				patch_bytes += int(mtoken, 16).to_bytes(1, "little")
			elif len(mtoken) == 4:
				patch_bytes += int(mtoken, 16).to_bytes(2, "little")
			elif len(mtoken) == 8:
				patch_bytes += int(mtoken, 16).to_bytes(4, "little")
			else:
				raise ValueError
		except:
			raise ValueError(f"Invalid patch data: {token} (line {line_no})")
	
	return patch_bytes


def parse_input(file_data):
	parsed_input = []
	
	preprocessed_lines = preprocess_input(file_data)
	for line_idx, line_text in enumerate(preprocessed_lines):
		line_no = line_idx + 1
		
		if len(line_text) == 0:
			continue
		
		command = {}
		command["line"] = line_no
		
		if line_text[0] == "!":
			command["type"] = "declaration"
			command["data"] = parse_declaration(line_text[1:], line_no)
		
		elif line_text[0] == "@":
			command["type"] = "new_offset"
			command["data"] = parse_new_offset(line_text[1:], line_no)
		
		else:
			command["type"] = "patch_data"
			command["data"] = parse_patch_data(line_text, line_no)
		
		parsed_input.append(command)
	
	parsed_input.append({
		"type" : "end",
		"data" : None,
		"line" : len(preprocessed_lines)
	})
	
	return parsed_input


def ips_create_records(parsed_input):
	file_raw = False
	ram_start = ds_ram_start
	rom_offset = nds_file_offset
	
	records = []
	pending_patch_bytes = b""
	offset = None
	
	# Handle declarations at the top of the file (changing operating mode in some way)
	while parsed_input[0]["type"] == "declaration":
		if parsed_input[0]["data"] == "DSi":
			ram_start = dsi_ram_start
		elif parsed_input[0]["data"] == "Raw":
			file_raw = True
		else:
			raise ValueError(f"Unknown declaration: {parsed_input[0]['data']} (line {parsed_input[0]['line']})")
		
		parsed_input = parsed_input[1:]
	
	# Handle all other commands
	for command in parsed_input:
		if command["type"] == "declaration":
			raise ValueError(f"Declaration not at top of file: {command['data']} (line {command['line']})")
		
		elif command["type"] in [ "new_offset", "end" ]:
			if len(pending_patch_bytes) > 0:
				# TODO: catch if the size is bigger than 65535. Automatically make a separate record?
				records.append({
					"offset" : offset.to_bytes(3, "big"),
					"size"   : len(pending_patch_bytes).to_bytes(2, "big"),
					"data"   : pending_patch_bytes
				})
			
			if command["type"] == "end":
				return records, not file_raw
			
			pending_patch_bytes = b""
			
			offset = command["data"]
			if not file_raw:
				offset = offset - ram_start + rom_offset
		
		elif command["type"] == "patch_data":
			if offset == None:
				raise ValueError(f"Patch data defined without offset (line {command['line']})")
			
			pending_patch_bytes += command["data"]
		
		else:
			raise ValueError(f"Unknown command type (line {command['line']})")
	
	raise ValueError("No end command in parsed input")


def ips_write_file(ips_records, out_file, write_a9):
	# Signature
	out_file.write(b"PATCH")
	
	# All records
	for record in ips_records:
		out_file.write(record["offset"])
		out_file.write(record["size"])
		out_file.write(record["data"])
	
	# Footer
	out_file.write(b"EOF")
	
	if write_a9:
		# 0xA9 footer byte for nds-bootstrap
		out_file.write(b"\xA9")


def convert_ips(in_file, out_file):
	input_data = parse_input(in_file.read())
	ips_records, a9_only = ips_create_records(input_data)
	ips_write_file(ips_records, out_file, a9_only)


def ips_convert_main():
	parser = argparse.ArgumentParser()
	parser.add_argument("input", type=argparse.FileType("r"))
	parser.add_argument("-o", "--output", type=argparse.FileType("wb"), default=sys.stdout.buffer)
	
	args = parser.parse_args()
	
	convert_ips(args.input, args.output)


if __name__ == "__main__":
	ips_convert_main()
