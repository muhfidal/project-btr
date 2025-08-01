import binascii
import struct

def parse_game_data(hex_string):
    """
    Menganalisis string heksadesimal data game berdasarkan pola yang diamati:
    [0x32] [0x08] [0x08] [integer_varint] [0x15] [float_4_byte]
    """
    try:
        raw_bytes = binascii.unhexlify(hex_string)

        if not raw_bytes or raw_bytes[0] != 0x32:
            return {"error": "Byte awal tidak valid (bukan 0x32)."}

        # Mengasumsikan header tetap 0x32 0x08 0x08
        # Kemudian diikuti oleh integer (varint)
        # Cari akhir varint (byte yang tidak memiliki MSB set)
        varint_start_index = 3
        varint_end_index = varint_start_index
        while varint_end_index < len(raw_bytes) and (raw_bytes[varint_end_index] & 0x80):
            varint_end_index += 1
        varint_end_index += 1 # Termasuk byte terakhir tanpa MSB

        varint_bytes = raw_bytes[varint_start_index:varint_end_index]
        
        # Dekode varint Protobuf (little-endian)
        integer_value = 0
        shift = 0
        for byte in varint_bytes:
            integer_value |= (byte & 0x7F) << shift
            shift += 7
        
        # Float diasumsikan 4 byte setelah varint dan byte 0x15
        # Posisi byte 0x15 adalah setelah varint_end_index
        # Jadi, float dimulai 1 byte setelah varint_end_index (untuk byte 0x15 itu sendiri)
        float_start_index = varint_end_index + 1
        float_bytes = raw_bytes[float_start_index : float_start_index + 4]

        if len(float_bytes) != 4:
            return {"error": "Tidak cukup byte untuk nilai float."}

        # Menggunakan struct.unpack untuk mendekode sebagai float little-endian ('<f')
        float_value = struct.unpack('<f', float_bytes)[0]

        return {
            "counter_or_id": integer_value, # Ini adalah nilai integer yang meningkat
            "graph_value": float_value      # Ini adalah nilai float grafik
        }

    except Exception as e:
        return {"error": str(e)}

# Data yang akan dianalisis
hex_strings_to_analyze = [
    "320808e301155c8f0b42",
    "320808e40115b81e0e42",
    "320808e5011514ae1042",
    "320808e60115713d1342",
    "320808e70115cdcc1542"
]

print("--- Analisis Data WebSocket Game (Nilai Grafik) ---")
for hs in hex_strings_to_analyze:
    print(f"Data Hex: {hs}")
    result = parse_game_data(hs)
    if "error" in result:
        print(f"  Error: {result['error']}")
    else:
        print(f"  Nilai ID/Counter: {result['counter_or_id']}")
        print(f"  Nilai Grafik: {result['graph_value']:.6f}") # Format float ke 6 desimal
    print("-" * 40) 