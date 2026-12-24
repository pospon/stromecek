PIXELS = 25
DATA_PIN = 12
CLOCK_PIN = 25
# The hardware range is 0-31; higher values dazzle and overload weak power supplies.
MAX_LEVEL = 15


def encode_frame(pixels, brightness):
    level = max(1, round(brightness / 100 * MAX_LEVEL))
    data = bytearray(4)
    for r, g, b in pixels:
        data.append(0b11100000 | level)
        data.extend(int(255 * min(1.0, max(0.0, c))) for c in (b, g, r))
    return bytes(data + bytes(5))


class GpioDriver:
    """The tree is wired to GPIO 12 and 25, which have no hardware SPI."""

    def __init__(self):
        import lgpio
        self._gpio = lgpio
        self._chip = lgpio.gpiochip_open(0)
        lgpio.gpio_claim_output(self._chip, DATA_PIN, 0)
        lgpio.gpio_claim_output(self._chip, CLOCK_PIN, 0)

    def write(self, data):
        write, chip = self._gpio.gpio_write, self._chip
        last = None
        for byte in data:
            for shift in range(7, -1, -1):
                bit = byte >> shift & 1
                if bit != last:
                    write(chip, DATA_PIN, bit)
                    last = bit
                write(chip, CLOCK_PIN, 1)
                write(chip, CLOCK_PIN, 0)
