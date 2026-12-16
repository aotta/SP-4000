cmake_minimum_required(VERSION 3.13)

set(PICO_BOARD waveshare_rp2350_pizero)
set(PICO_BOARD_HEADER_DIRS ${CMAKE_CURRENT_LIST_DIR}/boards)
set(PICO_PLATFORM rp2350-arm-s)

include(pico_sdk_import.cmake)
project(sp400_pizero C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

add_subdirectory(libdvi)

add_executable(sp400_pizero
  src/main.c
  src/sp400sys.c
  src/sp400fast.c
  src/paper.c
  src/video.c
  src/export.c
  src/spool.c
  src/textcap.c
  src/sdcard.c
  src/rom.c
  emu/m68emu.c
  emu/m68_ops.c
  emu/m68tmr.c
  emu/stepper.c
  fatfs/ff.c
  fatfs/ffunicode.c
  psram/sfe_psram.c
)

target_include_directories(sp400_pizero PRIVATE src emu fatfs psram)

target_compile_definitions(sp400_pizero PRIVATE
  DVI_VERTICAL_REPEAT=1
  DVI_N_TMDS_BUFFERS=3
  DVI_SYMBOLS_PER_WORD=2
  PICO_STACK_SIZE=0x1000
  PICO_CORE1_STACK_SIZE=0x800
  NDEBUG
  PICO_BUILD=1
)
target_compile_options(sp400_pizero PRIVATE -O2 -Wall -Wno-unused-function)
set_source_files_properties(emu/m68emu.c emu/m68_ops.c emu/m68tmr.c emu/stepper.c src/sp400sys.c src/sp400fast.c PROPERTIES COMPILE_OPTIONS "-O3")

# tutto in RAM: niente attese della flash mentre il core 1 genera il video
pico_set_binary_type(sp400_pizero copy_to_ram)

target_link_libraries(sp400_pizero
  pico_stdlib
  pico_multicore
  hardware_uart
  hardware_spi
  hardware_pio
  hardware_dma
  hardware_pwm
  hardware_vreg
  hardware_sync
  libdvi
)

pico_enable_stdio_usb(sp400_pizero 1)
pico_enable_stdio_uart(sp400_pizero 0)
pico_add_extra_outputs(sp400_pizero)
