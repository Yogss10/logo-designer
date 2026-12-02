"""Logo Designer - a Python turtle graphics mini project.

Draws logos made of filled polygons with straight and cubic Bezier edges using
turtle, transforms them with homogeneous-coordinate matrices, saves logo data
to a text file and exports logos as PNG images.  Run:  python3 logo_designer.py
"""
import turtle as T
import math
import os
import struct
import time
import zlib

# Logo data structure (one dict per logo):
#   {"name": str,
#    "polygons": [{"colour": str, "edges": [[(x, y), ...], ...]}, ...],
#    "transforms": [("rotate", deg), ("scale", sx, sy), ("reflect", "x"), ...]}
# An edge with 2 points is a straight line, 4 points is a cubic Bezier curve.
# Edges of a polygon run end-to-start, so the polygon can be filled.

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FILE = os.path.join(HERE, "logos.txt")
VIEW_SIZE = 480          # logos are fitted into a square of this many pixels
COLOURS = {"r": "red", "o": "orange", "y": "gold", "g": "green", "b": "blue",
           "n": "navy", "p": "purple", "m": "maroon", "k": "black"}


# ---------------------------------------------------------------- user input
def ask_number(prompt):
    # Keep asking until the user types a valid number
    while True:
        try:
            return float(input(prompt))
        except ValueError:
            print("  Please enter a number, e.g. 2 or -1.5")


def ask_choice(prompt, options):
    # Keep asking until the answer is one of the options (case-insensitive)
    while True:
        answer = input(prompt).strip().lower()
        if answer in options:
            return answer
        print("  Please enter one of: " + ", ".join(options))


def ask_point(prompt):
    # Read a point typed as x,y
    while True:
        try:
            return parse_point(input(prompt))
        except ValueError:
            print("  Please type the point as x,y  e.g. 10,-25")


def ask_colour():
    # Single letter for common colours, or any turtle colour name / #hex
    letters = " ".join(key + "=" + name for key, name in COLOURS.items())
    while True:
        answer = input("Fill colour (" + letters + ", or a name / #hex): ").strip()
        colour = COLOURS.get(answer.lower(), answer)
        try:
            T.fillcolor(colour)      # turtle rejects unknown colours
            return colour
        except T.TurtleGraphicsError:
            print("  Unknown colour, try again")


# ------------------------------------------------------------- file handling
def parse_point(text):
    # "x,y" -> (x, y); raises ValueError if malformed
    x, y = text.split(",")
    return (float(x), float(y))


def read_logo_file(path):
    # Read every logo in the file; raises ValueError with the bad line number
    logos = []
    logo = None
    with open(path) as file:
        for line_no, line in enumerate(file, 1):
            words = line.split()
            if not words or words[0].startswith("#"):
                continue
            try:
                if words[0] == "logo":
                    logo = {"name": " ".join(words[1:]), "polygons": [], "transforms": []}
                elif words[0] == "polygon":
                    logo["polygons"].append({"colour": words[1], "edges": []})
                elif words[0] == "transform":
                    logo["transforms"].append(parse_transform(words[1:]))
                elif words[0] == "end":
                    logos.append(logo)
                    logo = None
                else:
                    edge = [parse_point(word) for word in words]
                    if len(edge) not in (2, 4):
                        raise ValueError("an edge needs 2 or 4 points")
                    logo["polygons"][-1]["edges"].append(edge)
            except (ValueError, IndexError, TypeError) as error:
                raise ValueError(f"line {line_no}: {line.strip()!r} ({error})")
    return logos


def parse_transform(words):
    # ["rotate", "45"] -> ("rotate", 45.0); ["reflect", "x"] -> ("reflect", "x")
    kind = words[0]
    if kind == "reflect":
        if words[1] not in ("x", "y"):
            raise ValueError("reflect needs x or y")
        return ("reflect", words[1])
    sizes = {"translate": 2, "rotate": 1, "scale": 2, "shear": 2}
    if kind not in sizes or len(words) != sizes[kind] + 1:
        raise ValueError("unknown transform")
    return tuple([kind] + [float(word) for word in words[1:]])


def logo_to_text(logo):
    # Write a logo in the same format read_logo_file reads
    lines = ["logo " + logo["name"]]
    for polygon in logo["polygons"]:
        lines.append("polygon " + polygon["colour"])
        for edge in polygon["edges"]:
            lines.append(" ".join(f"{x:g},{y:g}" for x, y in edge))
    for transform in logo["transforms"]:
        lines.append("transform " + " ".join(f"{v:g}" if isinstance(v, float) else v
                                             for v in transform))
    lines.append("end")
    return "\n".join(lines) + "\n\n"


def save_logo(logo):
    name = input(f"File to save to (Enter for {os.path.basename(DEFAULT_FILE)}): ").strip()
    path = DEFAULT_FILE if name == "" else os.path.join(HERE, name)
    if not path.endswith(".txt"):
        path += ".txt"
    try:
        with open(path, "a") as file:      # append, so one file can hold many logos
            file.write(logo_to_text(logo))
        print("Saved to " + path)
    except OSError as error:
        print("Could not save: " + str(error))


# ---------------------------------------- homogeneous coordinate transforms
def mat_mult(A, B):
    # 3x3 matrix times 3x3 matrix
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def apply_matrix(M, point):
    # 3x3 matrix times the homogeneous point (x, y, 1); divide by w
    x, y = point
    w = M[2][0] * x + M[2][1] * y + M[2][2]
    return ((M[0][0] * x + M[0][1] * y + M[0][2]) / w,
            (M[1][0] * x + M[1][1] * y + M[1][2]) / w)


def translate_m(dx, dy):
    return [[1, 0, dx], [0, 1, dy], [0, 0, 1]]


def rotate_m(degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def scale_m(sx, sy):
    return [[sx, 0, 0], [0, sy, 0], [0, 0, 1]]


def shear_m(shx, shy):
    return [[1, shx, 0], [shy, 1, 0], [0, 0, 1]]


def reflect_m(axis):
    return scale_m(1, -1) if axis == "x" else scale_m(-1, 1)


def about(M, centre):
    # Apply M about centre instead of the origin: T(c) . M . T(-c)
    cx, cy = centre
    return mat_mult(translate_m(cx, cy), mat_mult(M, translate_m(-cx, -cy)))


def build_matrix(transforms, centre):
    # Compose all transforms into ONE matrix (applied in the order listed).
    # Rotate/scale/shear/reflect act about the logo's current centre.
    M = translate_m(0, 0)
    for transform in transforms:
        kind = transform[0]
        if kind == "translate":
            step = translate_m(transform[1], transform[2])
        else:
            if kind == "rotate":
                step = rotate_m(transform[1])
            elif kind == "scale":
                step = scale_m(transform[1], transform[2])
            elif kind == "shear":
                step = shear_m(transform[1], transform[2])
            else:
                step = reflect_m(transform[1])
            step = about(step, apply_matrix(M, centre))
        M = mat_mult(step, M)       # later transforms multiply on the left
    return M


def all_points(polygons):
    return [p for polygon in polygons for edge in polygon["edges"] for p in edge]


def bounding_box(points):
    xs = [x for x, y in points]
    ys = [y for x, y in points]
    return min(xs), min(ys), max(xs), max(ys)


def centre_of(points):
    x0, y0, x1, y1 = bounding_box(points)
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def fit_matrix(points, size_px=VIEW_SIZE):
    # Scale and move the points so they fill the window, centred.
    # Control points enclose each Bezier curve, so their box encloses the logo.
    x0, y0, x1, y1 = bounding_box(points)
    size = max(x1 - x0, y1 - y0, 1e-9)
    s = size_px / size
    return mat_mult(scale_m(s, s), translate_m(-(x0 + x1) / 2, -(y0 + y1) / 2))


# ------------------------------------------------------------------ drawing
def bezier_point(P, t):
    # Cubic Bezier: (1-t)^3 P0 + 3t(1-t)^2 P1 + 3t^2(1-t) P2 + t^3 P3
    u = 1 - t
    return (u ** 3 * P[0][0] + 3 * t * u * u * P[1][0] + 3 * t * t * u * P[2][0] + t ** 3 * P[3][0],
            u ** 3 * P[0][1] + 3 * t * u * u * P[1][1] + 3 * t * t * u * P[2][1] + t ** 3 * P[3][1])


def draw_polygon(polygon, M, outline_only=False, animate=False):
    # Transform the control points (curves keep their shape), then trace edges.
    # When animating, the outline is traced first and the colour fills in after.
    edges = [[apply_matrix(M, p) for p in edge] for edge in polygon["edges"]]
    if not edges:
        return
    T.pu()
    T.goto(edges[0][0])
    T.pd()
    if outline_only:
        T.pencolor("lightgrey")
    else:
        T.color(polygon["colour"])
        T.begin_fill()
    for edge in edges:
        if len(edge) == 4:
            for i in range(1, 51):
                T.goto(bezier_point(edge, i / 50))
        else:
            T.goto(edge[1])
    if not outline_only:
        if animate:
            time.sleep(0.4)      # pause on the finished outline before colouring
        T.end_fill()
        if animate:
            T.update()
            time.sleep(0.4)


def describe(transforms):
    # [("rotate", 45.0), ("reflect", "x")] -> "rotate 45, reflect x"
    return ", ".join(" ".join(f"{v:g}" if isinstance(v, float) else v for v in t)
                     for t in transforms)


def show(polygons, transforms, animate=True):
    # Original as a grey outline, transformed version filled, both fitted to the window.
    # animate=True lets the user watch the coloured logo being drawn and filled.
    M = build_matrix(transforms, centre_of(all_points(polygons)))
    moved = [apply_matrix(M, p) for p in all_points(polygons)]
    view = fit_matrix(all_points(polygons) + moved)
    T.tracer(0)                     # grey outline and title appear instantly
    T.clear()
    T.pu()
    T.goto(-290, 270)
    T.pencolor("black")
    T.write("Transformed: " + describe(transforms) + "  (grey = original)" if transforms else "Original",
            font=("Arial", 12, "normal"))
    if transforms:
        for polygon in polygons:
            draw_polygon(polygon, view, outline_only=True)
    T.update()
    if animate:
        T.tracer(1)                 # show every step of the pen
        T.showturtle()
    for polygon in polygons:
        draw_polygon(polygon, mat_mult(view, M), animate=animate)
    T.hideturtle()
    T.tracer(0)
    T.update()


# --------------------------------------------------------------- PNG export
# Turtle can only save .eps, so the logo is redrawn into a pixel grid and
# written as a PNG using only the standard library (zlib, struct).
PNG_SIZE = 1000          # width and height of the saved image in pixels
SUPERSAMPLE = 2          # draw at 2x size then average, for smooth edges


def polygon_outline(polygon, M):
    # The polygon as a list of points, with each Bezier curve split into segments
    points = []
    for edge in polygon["edges"]:
        edge = [apply_matrix(M, p) for p in edge]
        if len(edge) == 4:
            points.extend(bezier_point(edge, i / 50) for i in range(50))
        else:
            points.append(edge[0])
    return points


def fill_polygon(pixels, size, points, rgba):
    # Scanline fill: on each pixel row find where the edges cross, fill between pairs
    n = len(points)
    for row in range(size):
        y = row + 0.5
        crossings = []
        for i in range(n):
            (x1, y1), (x2, y2) = points[i], points[(i + 1) % n]
            if (y1 <= y) != (y2 <= y):
                crossings.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        crossings.sort()
        for a, b in zip(crossings[0::2], crossings[1::2]):
            start, end = max(0, round(a)), min(size, round(b))
            if end > start:
                pixels[row][start * 4:end * 4] = rgba * (end - start)


def write_png(path, rows, width, height):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))
    raw = b"".join(b"\x00" + bytes(row) for row in rows)      # filter type 0 per row
    with open(path, "wb") as file:
        file.write(b"\x89PNG\r\n\x1a\n")
        file.write(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
        file.write(chunk(b"IDAT", zlib.compress(raw, 9)))
        file.write(chunk(b"IEND", b""))


def export_png(polygons, transforms, path):
    # Draw the (transformed) logo on a transparent background and save it
    big = PNG_SIZE * SUPERSAMPLE
    M = build_matrix(transforms, centre_of(all_points(polygons)))
    fit = fit_matrix([apply_matrix(M, p) for p in all_points(polygons)], big * 0.9)
    to_pixels = mat_mult([[1, 0, big / 2], [0, -1, big / 2], [0, 0, 1]], mat_mult(fit, M))
    pixels = [bytearray(big * 4) for _ in range(big)]
    for polygon in polygons:
        r, g, b = T.getcanvas().winfo_rgb(polygon["colour"])    # turtle knows the colour names
        fill_polygon(pixels, big, polygon_outline(polygon, to_pixels),
                     bytes([r // 257, g // 257, b // 257, 255]))
    # Average each SUPERSAMPLE x SUPERSAMPLE block into one pixel (smooth edges)
    k = SUPERSAMPLE
    rows = []
    for row in range(PNG_SIZE):
        block = pixels[row * k:(row + 1) * k]
        out = bytearray(PNG_SIZE * 4)
        for col in range(PNG_SIZE):
            for c in range(4):
                total = 0
                alpha = 0
                for line in block:
                    for dx in range(k):
                        i = ((col * k + dx) * 4)
                        total += line[i + c] * line[i + 3] if c < 3 else line[i + 3]
                        alpha += line[i + 3]
                out[col * 4 + c] = total // alpha if c < 3 and alpha else total // (k * k)
        rows.append(out)
    write_png(path, rows, PNG_SIZE, PNG_SIZE)


def save_png(logo, transforms):
    default = logo["name"] + ".png"
    name = input(f"PNG file name (Enter for {default}): ").strip() or default
    if not name.lower().endswith(".png"):
        name += ".png"
    path = os.path.join(HERE, name)
    print("Saving image...")
    try:
        export_png(logo["polygons"], transforms, path)
        print("Saved " + path)
    except OSError as error:
        print("Could not save: " + str(error))


# ------------------------------------------------------------ user dialogs
def ask_transforms(polygons, saved):
    # The user picks transformations one at a time; the window shows the result after each
    transforms = []
    options = ["t", "r", "s", "h", "f"] + (["l"] if saved else []) + ["u", "d"]
    while True:
        print("\nTransformations applied so far: " + (describe(transforms) or "none"))
        print("  t) Translate (move)       r) Rotate")
        print("  s) Scale (resize)         h) Shear (skew)")
        print("  f) Reflect (mirror)" + ("       l) Load the transformations saved with this logo"
                                         if saved else ""))
        print("  u) Undo the last one      d) Done")
        choice = ask_choice("Choose a transformation: ", options)
        if choice == "d":
            return transforms
        if choice == "u":
            if transforms:
                transforms.pop()
            else:
                print("  Nothing to undo")
        elif choice == "l":
            transforms.extend(saved)
        elif choice == "t":
            transforms.append(("translate", ask_number("  Move in x: "), ask_number("  Move in y: ")))
        elif choice == "r":
            transforms.append(("rotate", ask_number("  Angle in degrees (anticlockwise): ")))
        elif choice == "s":
            transforms.append(("scale", ask_number("  Scale factor in x: "),
                               ask_number("  Scale factor in y: ")))
        elif choice == "h":
            transforms.append(("shear", ask_number("  Shear factor in x: "),
                               ask_number("  Shear factor in y: ")))
        else:
            transforms.append(("reflect", ask_choice("  Reflect about which axis? (x/y): ", ["x", "y"])))
        show(polygons, transforms)


def ask_polygon(existing):
    # Build one closed polygon edge by edge; it closes back to the start point.
    # existing = polygons already drawn, so the preview shows the whole logo
    colour = ask_colour()
    start = ask_point("Start point x,y: ")
    current = start
    edges = []
    while True:
        choice = ask_choice("Next edge  l=line  c=curve  d=done (close polygon): ", ["l", "c", "d"])
        if choice == "d":
            if current != start:
                edges.append([current, start])
            return {"colour": colour, "edges": edges}
        if choice == "l":
            end = ask_point("  Line to x,y: ")
            edges.append([current, end])
        else:
            c1 = ask_point("  Control point 1 x,y: ")
            c2 = ask_point("  Control point 2 x,y: ")
            end = ask_point("  Curve ends at x,y: ")
            edges.append([current, c1, c2, end])
        current = end
        show(existing + [{"colour": colour, "edges": edges}], [], animate=False)


def create_logo():
    polygons = []
    name = input("Name for your logo: ").strip() or "My logo"
    while True:
        print(f"\nPolygon {len(polygons) + 1}:")
        polygon = ask_polygon(polygons)
        if polygon["edges"]:
            polygons.append(polygon)
            show(polygons, [])
        if ask_choice("Add another polygon? (y/n): ", ["y", "n"]) == "n" and polygons:
            return {"name": name, "polygons": polygons, "transforms": []}


def choose_logo_from_file():
    name = input(f"Logo file (Enter for {os.path.basename(DEFAULT_FILE)}): ").strip()
    path = DEFAULT_FILE if name == "" else os.path.join(HERE, name)
    try:
        logos = read_logo_file(path)
    except OSError:
        print("Cannot open " + path)
        return None
    except ValueError as error:
        print("Problem in the file, " + str(error))
        return None
    if not logos:
        print("No logos in that file")
        return None
    for i, logo in enumerate(logos, 1):
        print(f"  {i}) {logo['name']}")
    numbers = [str(i) for i in range(1, len(logos) + 1)]
    return logos[int(ask_choice("Which logo? ", numbers)) - 1]


def run_logo(logo):
    # Show the logo, apply transformations, offer to save the data and a PNG
    show(logo["polygons"], [])
    transforms = []
    if ask_choice("Do you want to transform this logo? (y/n): ", ["y", "n"]) == "y":
        transforms = ask_transforms(logo["polygons"], logo["transforms"])
        if transforms and ask_choice("Save this logo and its transformations? (y/n): ",
                                     ["y", "n"]) == "y":
            save_logo({"name": logo["name"], "polygons": logo["polygons"], "transforms": transforms})
    if ask_choice("Download the logo as a PNG image? (y/n): ", ["y", "n"]) == "y":
        save_png(logo, transforms)


def main():
    T.setup(620, 620)
    T.title("Logo Designer")
    T.hideturtle()
    T.speed(0)
    T.shape("turtle")
    T.delay(5)           # ms between animation frames: lower = faster drawing
    print("Logo Designer - type your answers here, the logo appears in the turtle window.")
    while True:
        print("\n1) Load a logo from a file   2) Draw your own logo   q) Quit")
        choice = ask_choice("Choose 1, 2 or q: ", ["1", "2", "q"])
        if choice == "q":
            break
        logo = choose_logo_from_file() if choice == "1" else create_logo()
        if logo:
            run_logo(logo)
    T.bye()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError, T.Terminator):   # Ctrl+C or window closed
        pass
    print("\nThank you for using the Logo Designer. Have a good day!")
