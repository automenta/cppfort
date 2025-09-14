export module parse_events;

import :trikeshed;  // Assuming TrikeShed module partition
import std;
import std:chrono;
import std:filesystem;
import std:functional;
import std:any;
import std:vector;
import std:string;
import std:optional;
import std:map;
import std:ostream;

// TypeMemento implementations for parse events (derived from TrikeShed)
export struct Int32Type : TypeMemento {
    int networkSize() override { return 4; }
};

export struct Int64Type : TypeMemento {
    int networkSize() override { return 8; }
};

export struct StringType : TypeMemento {
    int networkSize() override { return -1; }  // Variable
};

export struct InstantType : TypeMemento {
    int networkSize() override { return 8; }  // ms since epoch
};

// Create Scalar for a type
export Scalar createScalar(TypeMemento* type, std::string name) {
    return Scalar{type, std::move(name)};
}

// Parse event schema: Vect0r<Scalar> with required columns
export Vect0r<Scalar> parseEventSchema() {
    std::vector<Scalar> scalars;
    scalars.push_back(createScalar(new Int32Type{}, "event_type"));    // e.g., 1=token, 2=comment
    scalars.push_back(createScalar(new InstantType{}, "timestamp"));    // IoInstant
    scalars.push_back(createScalar(new StringType{}, "cas_hash"));      // MD4 hash of CAS blob
    scalars.push_back(createScalar(new Int64Type{}, "position"));       // Byte offset in source
    scalars.push_back(createScalar(new Int32Type{}, "length"));         // Length of segment
    scalars.push_back(createScalar(new StringType{}, "details"));       // e.g., "line:5 col:10 type:keyword"
    return Vect0r<Scalar>{static_cast<int>(scalars.size()),
                          [scalars = std::move(scalars)](int i) { return scalars[i]; }};
}

// Sample parse event row data (tblgen-like tuples)
struct ParseEventRow {
    int32_t event_type;
    std::chrono::system_clock::time_point timestamp;
    std::string cas_hash;
    int64_t position;
    int32_t length;
    std::string details;
};

// Create a sample Cursor for parse events (demonstrates tblgen tuple insertion with CAS)
export Cursor createParseEventCursor() {
    auto now = std::chrono::system_clock::now();
    std::vector<ParseEventRow> sample_rows = {
        {1, now, "md4:abc123def456", 0, 2, "line:1 col:1 type:keyword"},      // e.g., "if"
        {2, now, "md4:ghi789jkl012", 3, 5, "line:1 col:4 type:identifier"},   // e.g., "cond"
        {3, now, "md4:mno345pqr678", 9, 1, "line:1 col:10 type:operator"},    // e.g., "{"
        {1, now, "md4:stu901vwx234", 11, 3, "line:2 col:1 type:keyword"}      // e.g., "end"
    };

    auto schema = parseEventSchema();
    int col_count = schema.first;

    return Cursor{
        [row_count = sample_rows.size()]() { return row_count; },  // size
        [sample_rows, col_count](int row_idx) -> RowVec {  // get row
            auto& row_data = sample_rows[row_idx];
            return RowVec{
                [col_count]() { return col_count; },  // row size
                [row_data](int col_idx) -> Pai2<std::any, CellMeta> {  // get cell
                    std::any value;
                    switch (col_idx) {
                        case 0: value = row_data.event_type; break;
                        case 1: value = row_data.timestamp; break;
                        case 2: value = row_data.cas_hash; break;
                        case 3: value = row_data.position; break;
                        case 4: value = row_data.length; break;
                        case 5: value = row_data.details; break;
                    }
                    CellMeta meta = []() { return CoroutineContext{}; };
                    return Pai2<std::any, CellMeta>::create(std::move(value), std::move(meta));
                }
            };
        },
        Vect02<TypeMemento, std::string>{.first = 0, .second = [](int) { return Pai2<TypeMemento, std::string>{}; }},  // colIdx
        schema,  // scalars
        [](const std::string&) { return true; }  // writeISAM placeholder (uses TrikeShed impl)
    };
}

// Simple VLQ encoder for source maps (base64 VLQ: A-Z a-z 0-9 + / ,)
export std::string encodeVLQ(int64_t value) {
    std::string result;
    bool negative = value < 0;
    if (negative) value = -value * 2 + 1;
    else value *= 2;
    do {
        int digit = value & 0x1F;
        value >>= 5;
        if (value > 0) digit |= 0x20;
        char ch = (digit < 26 ? 'A' + digit : digit < 52 ? 'a' + (digit - 26) : digit < 62 ? '0' + (digit - 52) : digit == 62 ? '+' : '/');
        result += ch;
        if (negative && (value & 1)) {
            // Flip for negative continuation
            result.back() ^= 0x20;
        }
    } while (value > 0);
    return result;
}

// Generate JS-style source map (v3) from parse events Cursor
export std::string generateSourceMap(const Cursor& cursor, std::string source_file) {
    std::string map_json = R"({"version":3,"file":"reconstructed.cpp2","sources":[")" + source_file + R"("],"sourceRoot":"./cache","names":[],"mappings":")";
    std::string mappings;
    int generated_pos = 0;
    for (int row = 0; row < cursor.size(); ++row) {
        auto row_vec = cursor.get(row);
        auto event_type = std::any_cast<int32_t>(row_vec.get(0).first);
        auto position = std::any_cast<int64_t>(row_vec.get(3).first);
        auto length = std::any_cast<int32_t>(row_vec.get(4).first);
        auto details = std::any_cast<std::string>(row_vec.get(5).first);

        if (event_type == 1 || event_type == 3) {  // Token events
            // Parse original line/col from details (e.g., "line:5 col:10")
            size_t line_pos = details.find("line:");
            size_t col_pos = details.find("col:");
            int orig_line = line_pos != std::string::npos ? std::stoi(details.substr(line_pos + 5)) : 1;
            int orig_col = col_pos != std::string::npos ? std::stoi(details.substr(col_pos + 4)) : 0;

            // VLQ segments: generated_line=0 (flat), generated_col (pos shift), orig_line-1, orig_col
            std::string segment = encodeVLQ(0) + encodeVLQ(generated_pos) + encodeVLQ(orig_line - 1) + encodeVLQ(orig_col);
            mappings += (row > 0 ? ";" : "") + segment;
            generated_pos += length;
        }
    }
    map_json += mappings + R"(})";

    // Write to file (for demo)
    std::ofstream map_out("reconstructed.cpp2.map");
    map_out << map_json;
    map_out.close();

    return map_json;
}

// Demo usage (not exported, for testing when compiled)
void demo() {
    auto cursor = createParseEventCursor();
    auto schema = parseEventSchema();
    std::cout << "Schema columns: " << schema.first << std::endl;
    auto map = generateSourceMap(cursor, "original.cpp2");
    std::cout << "Source map generated: " << map.substr(0, 100) << "..." << std::endl;
}