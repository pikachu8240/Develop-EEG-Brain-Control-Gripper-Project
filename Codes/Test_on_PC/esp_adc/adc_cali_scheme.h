// Stand-in for the calibration functions of the ESP32 converter. analogRead() of Arduino.h already returns millivolts.
#pragma once
typedef int *adc_cali_handle_t;
enum { ADC_UNIT_1, ADC_ATTEN_DB_12, ADC_BITWIDTH_12 };
struct adc_cali_line_fitting_config_t { int unit_id, atten, bitwidth, default_vref; };
inline int adc_cali_create_scheme_line_fitting(const adc_cali_line_fitting_config_t *, adc_cali_handle_t *) { return 0; }
inline int adc_cali_raw_to_voltage(adc_cali_handle_t, int raw, int *mV) { *mV = raw; return 0; }
