import binascii

hex_strings = [
    "320808e301155c8f0b42",
    "320808e40115b81e0e42",
    "320808e5011514ae1042",
    "320808e60115713d1342",
    "320808e70115cdcc1542"
]

print("--- Dekode Heksadesimal ke Bytes ---")
for hex_str in hex_strings:
    try:
        decoded_bytes = binascii.unhexlify(hex_str)
        # print(f"Hex: {hex_str} -> Bytes: {decoded_bytes.hex()} (raw: {decoded_bytes})")
        # Menggunakan str.format untuk kompatibilitas yang lebih luas
        print("Hex: {} -> Bytes: {} (raw: {})".format(hex_str, decoded_bytes.hex(), decoded_bytes))
    except binascii.Error as e:
        print("Gagal mendekode {}: {}".format(hex_str, e))

print("\n--- Mengidentifikasi Byte Pertama (Hex: 32, Desimal: 50) ---")
for hex_str in hex_strings:
    try:
        decoded_bytes = binascii.unhexlify(hex_str)
        if decoded_bytes and decoded_bytes[0] == 0x32:
            print("Hex: {} dimulai dengan 0x32 (50 desimal).".format(hex_str))
        else:
            print("Hex: {} TIDAK dimulai dengan 0x32.".format(hex_str))
    except binascii.Error:
        pass # Sudah ditangani kesalahan dekode di atas 