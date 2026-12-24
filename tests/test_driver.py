from stromecek.driver import encode_frame

BLACK = (0.0, 0.0, 0.0)


def test_frame_has_start_25_pixels_and_end():
    data = encode_frame([BLACK] * 25, 100)
    assert len(data) == 4 + 25 * 4 + 5
    assert data[:4] == bytes(4)
    assert data[-5:] == bytes(5)


def test_pixel_is_sent_as_brightness_blue_green_red():
    data = encode_frame([(1.0, 0.5, 0.0)] + [BLACK] * 24, 100)
    assert data[5:8] == bytes([0, 127, 255])


def test_full_brightness_is_capped_to_half_of_the_hardware_range():
    assert encode_frame([BLACK] * 25, 100)[4] == 0b11100000 | 15


def test_lowest_brightness_still_shines():
    assert encode_frame([BLACK] * 25, 1)[4] == 0b11100000 | 1


def test_out_of_range_colour_is_clamped():
    data = encode_frame([(2.0, -1.0, 0.0)] + [BLACK] * 24, 100)
    assert data[5:8] == bytes([0, 0, 255])
