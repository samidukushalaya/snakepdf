PDF_JS = """
function setInterval(cb, ms) {
    var evalStr = "(" + cb.toString() + ")();";
    return app.setInterval(evalStr, ms);
}

var rand_seed = Date.now() % 2147483647;
function rand() {
    rand_seed = (rand_seed * 16807) % 2147483647;
    return rand_seed;
}

var GRID_WIDTH = ###GRID_WIDTH###;
var GRID_HEIGHT = ###GRID_HEIGHT###;
var TICK_INTERVAL = ###TICK_INTERVAL###;

// Globals
var snake_fields = [];
var food_fields = [];
var snake = [];
var dir = { dx: 1, dy: 0 };
var next_dir = { dx: 1, dy: 0 };
var food = { x: 0, y: 0 };
var score = 0;
var interval = 0;
var started = false;

function set_controls_visibility(state) {
    this.getField("B_up").hidden = !state;
    this.getField("B_down").hidden = !state;
    this.getField("B_left").hidden = !state;
    this.getField("B_right").hidden = !state;
}

function cell_has_snake(x, y) {
    for (var i = 0; i < snake.length; ++i) {
        if (snake[i].x == x && snake[i].y == y) {
            return true;
        }
    }
    return false;
}

function spawn_food() {
    var x, y;
    do {
        x = rand() % GRID_WIDTH;
        if (x < 0) x += GRID_WIDTH;
        y = rand() % GRID_HEIGHT;
        if (y < 0) y += GRID_HEIGHT;
    } while (cell_has_snake(x, y));
    food = { x: x, y: y };
}

function draw_updated_score() {
    this.getField("T_score").value = "Score: " + score;
}

function draw() {
    for (var x = 0; x < GRID_WIDTH; ++x) {
        for (var y = 0; y < GRID_HEIGHT; ++y) {
            snake_fields[x][y].hidden = true;
            food_fields[x][y].hidden = true;
        }
    }
    for (var i = 0; i < snake.length; ++i) {
        var seg = snake[i];
        snake_fields[seg.x][GRID_HEIGHT - 1 - seg.y].hidden = false;
    }
    food_fields[food.x][GRID_HEIGHT - 1 - food.y].hidden = false;
}

function game_init() {
    for (var x = 0; x < GRID_WIDTH; ++x) {
        snake_fields[x] = [];
        food_fields[x] = [];
        for (var y = 0; y < GRID_HEIGHT; ++y) {
            snake_fields[x][y] = this.getField("S_" + x + "_" + y);
            food_fields[x][y] = this.getField("F_" + x + "_" + y);
        }
    }

    snake = [
        { x: 7, y: 7 },
        { x: 6, y: 7 },
        { x: 5, y: 7 }
    ];
    dir = { dx: 1, dy: 0 };
    next_dir = { dx: 1, dy: 0 };
    score = 0;
    draw_updated_score();
    spawn_food();

    this.getField("B_start").hidden = true;
    set_controls_visibility(true);

    draw();

    interval = setInterval(game_tick, TICK_INTERVAL);
    started = true;
}

function set_direction(dx, dy) {
    if (dx == -dir.dx && dy == -dir.dy) {
        return;
    }
    next_dir = { dx: dx, dy: dy };
}

function game_over() {
    app.clearInterval(interval);
    started = false;
    app.alert("Game over! Score: " + score);
    this.getField("B_start").hidden = false;
    set_controls_visibility(false);
}

function step() {
    dir = next_dir;
    var head = snake[0];
    var new_head = { x: head.x + dir.dx, y: head.y + dir.dy };

    if (new_head.x < 0 || new_head.x >= GRID_WIDTH || new_head.y < 0 || new_head.y >= GRID_HEIGHT) {
        game_over();
        return;
    }

    if (cell_has_snake(new_head.x, new_head.y)) {
        game_over();
        return;
    }

    snake.unshift(new_head);

    if (new_head.x == food.x && new_head.y == food.y) {
        score++;
        draw_updated_score();
        spawn_food();
    } else {
        snake.pop();
    }
}

function game_tick() {
    if (!started) return;
    step();
    if (started) draw();
}

// Hide controls initially
set_controls_visibility(false);
"""

PX_SIZE = 20
GRID_WIDTH = 15
GRID_HEIGHT = 15
GRID_OFF_X = 156
GRID_OFF_Y = 380
TICK_INTERVAL = 400

objects = {}
field_indexes = []
next_id = 50


def alloc_id():
    global next_id
    oid = next_id
    next_id += 1
    return oid


def make_stream(content):
    data = content.encode("latin-1")
    return f"<< /Length {len(data)} >>\nstream\n{content}\nendstream"


def make_colored_rect(name, x, y, size, rgb, hidden=False):
    r, g, b = rgb
    # Fill color + 0.5pt gray border stroke so grid lines show in Adobe & Firefox
    ap_content = f"""q
{r} {g} {b} rg
0.5 0.5 0.5 RG
0.5 w
0.25 0.25 {size - 0.5} {size - 0.5} re
B
Q"""
    ap_id = alloc_id()
    ap_bytes = ap_content.encode("latin-1")
    objects[ap_id] = f"""<<
  /BBox [ 0 0 {size} {size} ]
  /FormType 1
  /Matrix [ 1 0 0 1 0 0 ]
  /Resources << /ProcSet [ /PDF ] >>
  /Subtype /Form
  /Type /XObject
  /Length {len(ap_bytes)}
>>
stream
{ap_content}
endstream"""

    # /F 2 = Hidden, /F 4 = Print (visible)
    flags = 2 if hidden else 4
    oid = alloc_id()
    objects[oid] = f"""<<
  /AP << /N {ap_id} 0 R >>
  /F {flags}
  /FT /Btn
  /Ff 1
  /MK << /BG [ {r} {g} {b} ] /BC [ 0.5 0.5 0.5 ] >>
  /Border [ 0 0 1 ]
  /P 16 0 R
  /Rect [ {x} {y} {x + size} {y + size} ]
  /Subtype /Widget
  /T ({name})
  /Type /Annot
>>"""
    field_indexes.append(oid)


# 1. Background grid (gray, always visible)
for x in range(GRID_WIDTH):
    for y in range(GRID_HEIGHT):
        x1 = GRID_OFF_X + x * PX_SIZE
        y1 = GRID_OFF_Y + y * PX_SIZE
        make_colored_rect(f"BG_{x}_{y}", x1, y1, PX_SIZE, (0.85, 0.85, 0.85), hidden=False)

# 2. Snake layer (black, hidden by default)
for x in range(GRID_WIDTH):
    for y in range(GRID_HEIGHT):
        x1 = GRID_OFF_X + x * PX_SIZE
        y1 = GRID_OFF_Y + y * PX_SIZE
        make_colored_rect(f"S_{x}_{y}", x1, y1, PX_SIZE, (0.0, 0.0, 0.0), hidden=True)

# 3. Food layer (red, hidden by default)
for x in range(GRID_WIDTH):
    for y in range(GRID_HEIGHT):
        x1 = GRID_OFF_X + x * PX_SIZE
        y1 = GRID_OFF_Y + y * PX_SIZE
        make_colored_rect(f"F_{x}_{y}", x1, y1, PX_SIZE, (0.8, 0.15, 0.15), hidden=True)


def add_button(label, name, x, y, width, height, js):
    script_id = alloc_id()
    objects[script_id] = make_stream(js)

    ap_content = f"""q
0.75 g
0 0 {width} {height} re
f
Q
q
1 1 {width} {height} re
W
n
BT
/HeBo 12 Tf
0 g
10 {height // 2 - 4} Td
({label}) Tj
ET
Q"""
    ap_id = alloc_id()
    ap_bytes = ap_content.encode("latin-1")
    objects[ap_id] = f"""<<
  /BBox [ 0.0 0.0 {width} {height} ]
  /FormType 1
  /Matrix [ 1.0 0.0 0.0 1.0 0.0 0.0 ]
  /Resources << /Font << /HeBo 10 0 R >> /ProcSet [ /PDF /Text ] >>
  /Subtype /Form
  /Type /XObject
  /Length {len(ap_bytes)}
>>
stream
{ap_content}
endstream"""

    btn_id = alloc_id()
    objects[btn_id] = f"""<<
  /A << /JS {script_id} 0 R /S /JavaScript >>
  /AP << /N {ap_id} 0 R >>
  /F 4
  /FT /Btn
  /Ff 65536
  /MK << /BG [ 0.75 ] /CA ({label}) >>
  /P 16 0 R
  /Rect [ {x} {y} {x + width} {y + height} ]
  /Subtype /Widget
  /T ({name})
  /Type /Annot
>>"""
    field_indexes.append(btn_id)


def add_text(label, name, x, y, width, height, js):
    script_id = alloc_id()
    objects[script_id] = make_stream(js)

    txt_id = alloc_id()
    objects[txt_id] = f"""<<
  /AA << /K << /JS {script_id} 0 R /S /JavaScript >> >>
  /F 4
  /FT /Tx
  /MK << >>
  /MaxLen 0
  /P 16 0 R
  /Rect [ {x} {y} {x + width} {y + height} ]
  /Subtype /Widget
  /T ({name})
  /V ({label})
  /Type /Annot
>>"""
    field_indexes.append(txt_id)


grid_center_x = GRID_OFF_X + (GRID_WIDTH * PX_SIZE) / 2
grid_center_y = GRID_OFF_Y + (GRID_HEIGHT * PX_SIZE) / 2

# D-pad controls
add_button("<", "B_left", GRID_OFF_X + 45, GRID_OFF_Y - 100, 50, 50, "set_direction(-1, 0);")
add_button(">", "B_right", GRID_OFF_X + 165, GRID_OFF_Y - 100, 50, 50, "set_direction(1, 0);")
add_button("^", "B_up", GRID_OFF_X + 105, GRID_OFF_Y - 70, 50, 50, "set_direction(0, -1);")
add_button("v", "B_down", GRID_OFF_X + 105, GRID_OFF_Y - 130, 50, 50, "set_direction(0, 1);")

# Start button
add_button("Start game", "B_start", grid_center_x - 50, grid_center_y - 50, 100, 100, "game_init();")

# Score box
add_text("Score: 0", "T_score", GRID_OFF_X + GRID_WIDTH * PX_SIZE + 10, GRID_OFF_Y + GRID_HEIGHT * PX_SIZE - 30, 100, 30, "")

fields_ref_str = " ".join(f"{i} 0 R" for i in field_indexes)
js_filled = (
    PDF_JS
    .replace("###GRID_WIDTH###", str(GRID_WIDTH))
    .replace("###GRID_HEIGHT###", str(GRID_HEIGHT))
    .replace("###TICK_INTERVAL###", str(TICK_INTERVAL))
)

objects[1] = f"""<<
  /AcroForm << /Fields [ {fields_ref_str} ] >>
  /Pages 2 0 R
  /OpenAction 17 0 R
  /Type /Catalog
>>"""
objects[2] = "<< /Count 1 /Kids [ 16 0 R ] /Type /Pages >>"
objects[3] = make_stream("")
objects[10] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"
objects[16] = """<<
  /Annots 21 0 R
  /Contents 3 0 R
  /CropBox [ 0.0 0.0 612.0 792.0 ]
  /MediaBox [ 0.0 0.0 612.0 792.0 ]
  /Parent 2 0 R
  /Resources << >>
  /Rotate 0
  /Type /Page
>>"""
objects[17] = "<< /JS 42 0 R /S /JavaScript >>"
objects[21] = f"[ {fields_ref_str} ]"
objects[42] = make_stream(js_filled)

max_id = max(objects.keys())
out = bytearray(b"%PDF-1.6\n")
offsets = {}

for oid in sorted(objects.keys()):
    offsets[oid] = len(out)
    out.extend(f"{oid} 0 obj\n{objects[oid]}\nendobj\n".encode("latin-1"))

xref_offset = len(out)
out.extend(f"xref\n0 {max_id + 1}\n".encode("latin-1"))
out.extend(b"0000000000 65535 f \n")
for oid in range(1, max_id + 1):
    if oid in offsets:
        out.extend(f"{offsets[oid]:010d} 00000 n \n".encode("latin-1"))
    else:
        out.extend(b"0000000000 65535 f \n")

out.extend(f"""trailer
<< /Size {max_id + 1} /Root 1 0 R >>
startxref
{xref_offset}
%%EOF
""".encode("latin-1"))

with open("snake.pdf", "wb") as f:
    f.write(out)

print("Generated snake.pdf with layered colors and grid lines!")