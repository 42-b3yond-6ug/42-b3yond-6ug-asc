file_path = 'struct.txt'
output_path = 'res.txt'

with open(file_path, 'r') as file:
    data = file.readlines()

extracted_names = [line.split('$')[0].strip() for line in data]
unique_names = list(set(extracted_names))

with open(output_path, 'w') as output_file:
    for name in unique_names:
        output_file.write(name + '\n')
