cmake_minimum_required(VERSION 3.16)
include(FetchContent)
FetchContent_Declare(sh2
  GIT_REPOSITORY https://github.com/ceva-dsp/sh2.git
  GIT_TAG b514b1e2586ddc195e553dac89fc94c637b25298
)
FetchContent_GetProperties(sh2)
if(NOT sh2_POPULATED)
  FetchContent_Populate(sh2)
endif()
set(SH2_SRC "${sh2_SOURCE_DIR}" CACHE PATH "SH2 checkout")
set(TT_SRC "/home/guwoh/Documents/EDABK/BioDevice/repositories/IMU-Library-by-TT/src" CACHE PATH "TT library source directory")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(bno_tt_idf)
