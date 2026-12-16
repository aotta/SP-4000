// Driver microSD in modalita' SPI per FatFs (SPI1: SCK 30, MOSI 31, MISO 40, CS 43)
#include <stdbool.h>
#include <string.h>
#include "pico/stdlib.h"
#include "hardware/spi.h"
#include "ff.h"
#include "diskio.h"

#define SD_SPI spi1
#define SD_SCK 30
#define SD_MOSI 31
#define SD_MISO 40
#define SD_CS 43

static volatile DSTATUS stat = STA_NOINIT;
static bool sdhc;

static inline void cs_low(void) { gpio_put(SD_CS, 0); }
static inline void cs_high(void) {
  gpio_put(SD_CS, 1);
  uint8_t ff = 0xFF;
  spi_write_blocking(SD_SPI, &ff, 1);
}
static inline uint8_t xfer(uint8_t b) {
  uint8_t r;
  spi_write_read_blocking(SD_SPI, &b, &r, 1);
  return r;
}

static bool wait_ready(uint32_t ms) {
  absolute_time_t t = make_timeout_time_ms(ms);
  do {
    if (xfer(0xFF) == 0xFF)
      return true;
  } while (absolute_time_diff_us(get_absolute_time(), t) > 0);
  return false;
}

static uint8_t send_cmd(uint8_t cmd, uint32_t arg) {
  if (cmd & 0x80) { // ACMD
    cmd &= 0x7F;
    uint8_t r = send_cmd(55, 0);
    if (r > 1)
      return r;
  }
  cs_high();
  cs_low();
  if (cmd != 0 && !wait_ready(500))
    return 0xFF;
  uint8_t buf[6] = {(uint8_t)(0x40 | cmd), (uint8_t)(arg >> 24), (uint8_t)(arg >> 16),
                    (uint8_t)(arg >> 8), (uint8_t)arg, 0x01};
  if (cmd == 0) buf[5] = 0x95;
  if (cmd == 8) buf[5] = 0x87;
  spi_write_blocking(SD_SPI, buf, 6);
  uint8_t r;
  for (int i = 0; i < 10; i++) {
    r = xfer(0xFF);
    if (!(r & 0x80))
      break;
  }
  return r;
}

static bool rx_block(uint8_t *buf, uint n) {
  absolute_time_t t = make_timeout_time_ms(200);
  uint8_t tok;
  do {
    tok = xfer(0xFF);
  } while (tok == 0xFF && absolute_time_diff_us(get_absolute_time(), t) > 0);
  if (tok != 0xFE)
    return false;
  spi_read_blocking(SD_SPI, 0xFF, buf, n);
  xfer(0xFF);
  xfer(0xFF); // CRC
  return true;
}

static bool tx_block(const uint8_t *buf, uint8_t token) {
  if (!wait_ready(500))
    return false;
  xfer(token);
  if (token == 0xFD)
    return true;
  spi_write_blocking(SD_SPI, buf, 512);
  xfer(0xFF);
  xfer(0xFF);
  return (xfer(0xFF) & 0x1F) == 0x05;
}

DSTATUS disk_initialize(BYTE pdrv) {
  if (pdrv)
    return STA_NOINIT;
  spi_init(SD_SPI, 400 * 1000);
  gpio_set_function(SD_SCK, GPIO_FUNC_SPI);
  gpio_set_function(SD_MOSI, GPIO_FUNC_SPI);
  gpio_set_function(SD_MISO, GPIO_FUNC_SPI);
  gpio_pull_up(SD_MISO);
  gpio_init(SD_CS);
  gpio_set_dir(SD_CS, GPIO_OUT);
  gpio_put(SD_CS, 1);
  for (int i = 0; i < 10; i++)
    xfer(0xFF);

  stat = STA_NOINIT;
  sdhc = false;
  if (send_cmd(0, 0) == 1) {
    absolute_time_t t = make_timeout_time_ms(1000);
    if (send_cmd(8, 0x1AA) == 1) { // SD v2
      uint8_t ocr[4];
      for (int i = 0; i < 4; i++) ocr[i] = xfer(0xFF);
      if (ocr[2] == 0x01 && ocr[3] == 0xAA) {
        while (absolute_time_diff_us(get_absolute_time(), t) > 0 && send_cmd(0x80 | 41, 1u << 30))
          ;
        if (absolute_time_diff_us(get_absolute_time(), t) > 0 && send_cmd(58, 0) == 0) {
          for (int i = 0; i < 4; i++) ocr[i] = xfer(0xFF);
          sdhc = ocr[0] & 0x40;
          stat = 0;
        }
      }
    } else { // SD v1 / MMC
      uint8_t cmd = (send_cmd(0x80 | 41, 0) <= 1) ? (0x80 | 41) : 1;
      while (absolute_time_diff_us(get_absolute_time(), t) > 0 && send_cmd(cmd, 0))
        ;
      if (absolute_time_diff_us(get_absolute_time(), t) > 0 && send_cmd(16, 512) == 0)
        stat = 0;
    }
  }
  cs_high();
  if (stat == 0)
    spi_set_baudrate(SD_SPI, 12500 * 1000);
  return stat;
}

DSTATUS disk_status(BYTE pdrv) { return pdrv ? STA_NOINIT : stat; }

DRESULT disk_read(BYTE pdrv, BYTE *buff, LBA_t sector, UINT count) {
  if (pdrv || !count) return RES_PARERR;
  if (stat & STA_NOINIT) return RES_NOTRDY;
  if (!sdhc) sector *= 512;
  DRESULT res = RES_ERROR;
  if (count == 1) {
    if (send_cmd(17, sector) == 0 && rx_block(buff, 512)) res = RES_OK;
  } else if (send_cmd(18, sector) == 0) {
    while (count && rx_block(buff, 512)) { buff += 512; count--; }
    send_cmd(12, 0);
    if (!count) res = RES_OK;
  }
  cs_high();
  return res;
}

DRESULT disk_write(BYTE pdrv, const BYTE *buff, LBA_t sector, UINT count) {
  if (pdrv || !count) return RES_PARERR;
  if (stat & STA_NOINIT) return RES_NOTRDY;
  if (!sdhc) sector *= 512;
  DRESULT res = RES_ERROR;
  if (count == 1) {
    if (send_cmd(24, sector) == 0 && tx_block(buff, 0xFE)) res = RES_OK;
  } else if (send_cmd(25, sector) == 0) {
    while (count && tx_block(buff, 0xFC)) { buff += 512; count--; }
    if (!tx_block(NULL, 0xFD)) count = 1;
    if (!count) res = RES_OK;
  }
  cs_high();
  return res;
}

DRESULT disk_ioctl(BYTE pdrv, BYTE cmd, void *buff) {
  if (pdrv) return RES_PARERR;
  if (stat & STA_NOINIT) return RES_NOTRDY;
  switch (cmd) {
  case CTRL_SYNC:
    cs_low();
    {
      bool ok = wait_ready(500);
      cs_high();
      return ok ? RES_OK : RES_ERROR;
    }
  case GET_BLOCK_SIZE:
    *(DWORD *)buff = 1;
    return RES_OK;
  default:
    return RES_PARERR;
  }
}
