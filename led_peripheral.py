#-------------------------------------------------------------------------------
#--- led_peripheral.py
#--- This implements a low level bluetooth low energy (BLE) periperhal.
#--- This peripheral implements the Boondocks LED Controller.  It contains a 
#--- single service with 8 characteristics:
#--------------------------------------------------------------------------------

import bluetooth
import random
import struct
import time
from ble_advertising import advertising_payload

from micropython import const

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_IRQ_GATTS_READ_REQUEST = const(4)

_FLAG_READ = const(0x0002)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_WRITE = const(0x0008)
_FLAG_NOTIFY = const(0x0010)

_MTU = const(244)

#--- Every BLE peripheral by default implements a UART service and two
#--- characteristics for TX and RX.  However, the use of the UART sercie
#--- is mutually exclusive with the custom service and characteristics
#--- that we implement for the LED controller, so these are really used.

_UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_TX = (
    bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"),
    _FLAG_READ | _FLAG_NOTIFY,
)
_UART_RX = (
    bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"),
#    _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE,
    _FLAG_WRITE,
)
_UART_SERVICE = (
    _UART_UUID,
    (_UART_TX, _UART_RX),
)

#--- Out custom service and characteristics.
#--- Define UUIDs for the service and characteristics
SERVICE_UUID = bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c50")
CHAR_UUIDS = [
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c51"),
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c52"),
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c53"),
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c54"),
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c55"),
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c56"),
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c57"),
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c58"),
    bluetooth.UUID("b00d0c55-1111-2222-3333-0000b00d0c59"),
]

#--- Set flags for the controller name descriptor
#--- Add iot as a descriptor of the ctrlType_char
controller_name_char = (CHAR_UUIDS[8], _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE)

#--- Create 8 characteristics; one readable with notify,
#--- one simply readable, and the rest writable
config_char = (CHAR_UUIDS[0], _FLAG_READ | _FLAG_NOTIFY | _FLAG_WRITE_NO_RESPONSE)
set_led_char = (CHAR_UUIDS[1], _FLAG_WRITE_NO_RESPONSE)
setBright_char = (CHAR_UUIDS[2], _FLAG_WRITE_NO_RESPONSE)
allOff_char = (CHAR_UUIDS[3], _FLAG_WRITE_NO_RESPONSE)
sceneSelect_char = (CHAR_UUIDS[4], _FLAG_WRITE_NO_RESPONSE)
sceneSave_char = (CHAR_UUIDS[5], _FLAG_WRITE_NO_RESPONSE)
ctrlType_char = (CHAR_UUIDS[6], _FLAG_WRITE_NO_RESPONSE, (controller_name_char,))
readID_char = (CHAR_UUIDS[7], _FLAG_READ)

#--- Create the BLE service and assign it's characteristics.  
#--- The service is a tuple of the form (service_uuid, (char1, char2, ...)) 
#--- where each char is a tuple of the form (char_uuid, flags).  
#--- The service is then registered with the BLE stack.
charSet = (config_char,
           set_led_char,
           readID_char,
           allOff_char,
           sceneSelect_char,
           sceneSave_char,
           ctrlType_char,
           setBright_char,
           )

service2 = (SERVICE_UUID, charSet)
SERVICES = (service2,)


#----------------------------------------
#--- The LEDPerpherial object definition.
#----------------------------------------
class LEDPeripheral:
    def __init__(self, ble, name="BoonLED"):
        self._ble = ble
        self._ble.active(True)
        self._ble.irq(self._irq)
        ((self._handle_config, 
          self._handle_setLED,
          self._handle_readID,
          self._handle_allOff, 
          self._handle_sceneSelect, 
          self._handle_sceneSave,
          self._handle_setCtrlType,
          self._handle_controllerName,
          self._handle_setBright, 
          ),) = self._ble.gatts_register_services(SERVICES)
        self._connections = set()
#        self._config_callback = None
#        print("setCtrlType: ", self._handle_setCtrlType)
#        print("controllerName: ", self._handle_controllerName)
#        print("readID: ", self._handle_readID)
        
        self._setLED_callback = None
        self._setBright_callback = None
        self._allOff_callback = None
        self._sceneSelect_callback = None
        self._sceneSave_callback = None
        self._setCtrlType_callback = None
        self._setID_callback = None
        self._long_string_data = None
        self._local_ID_string_data = None
        self._controllerName_callback = None
        self._payload = advertising_payload(name=name, services=[SERVICE_UUID])
        self._ble.config(mtu=_MTU)
        self._ble.gatts_set_buffer(self._handle_config, _MTU)
        self._ble.gatts_set_buffer(self._handle_setLED, _MTU)
        self._ble.gatts_set_buffer(self._handle_setBright, _MTU)
        self._ble.gatts_set_buffer(self._handle_allOff, _MTU)
        self._ble.gatts_set_buffer(self._handle_sceneSelect, _MTU)
        self._ble.gatts_set_buffer(self._handle_sceneSave, _MTU)
        self._ble.gatts_set_buffer(self._handle_setCtrlType, _MTU)
        self._ble.gatts_set_buffer(self._handle_readID, _MTU)
        self._ble.gatts_set_buffer(self._handle_controllerName, _MTU)
#        print("payload:", self._payload)
#        print("Length:", len(self._payload))
        self._advertise()

    #---------------------------------------------------------
    #--- The main interrupt service routine for the peripheral.
    #---------------------------------------------------------
    def _irq(self, event, data):
        # Track connections so we can send notifications.
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data
            print("New connection", conn_handle)
            self._connections.add(conn_handle)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data
            print("Disconnected", conn_handle)
            self._connections.remove(conn_handle)
            # Start advertising again to allow a new connection.
            self._advertise()
        elif event == _IRQ_GATTS_WRITE:
            conn_handle, value_handle = data
            value = self._ble.gatts_read(value_handle)
#            print("Write request on handle:", value_handle, "with value:", value)
#            print("setType handle:", self._handle_setCtrlType)
#            print("Callback:", self._setCtrlType_callback)
            if value_handle == self._handle_setLED and self._setLED_callback:
                self._setLED_callback(value)
            elif value_handle == self._handle_setBright and self._setBright_callback:
                self._setBright_callback(value)
            elif value_handle == self._handle_allOff and self._allOff_callback:
                self._allOff_callback(value)
            elif value_handle == self._handle_sceneSelect and self._sceneSelect_callback:
                self._sceneSelect_callback(value)
            elif value_handle == self._handle_sceneSave and self._sceneSave_callback:
                self._sceneSave_callback(value)
            elif value_handle == self._handle_setCtrlType and self._setCtrlType_callback:
                self._setCtrlType_callback(value)
            elif value_handle == self._handle_controllerName and self._controllerName_callback:
                self._controllerName_callback(value)
            #--- Sending the config message is now triggered by a write.
            elif value_handle == self._handle_config:
                # Send long string if config characteristic is being read
                if self._long_string_data:
                    self.send_long_string(self._long_string_data, self._handle_config)
                else:
                    self.send(b'Missing config')
            else:
                print("Handle without a callback: ", value_handle)
        elif event == _IRQ_GATTS_READ_REQUEST:
            conn_handle, value_handle = data
            if value_handle == self._handle_readID:
                if self._local_ID_string_data:
                    #--- Only need one write to the characteristic because it will
                    #--- stay there for future reads until it is overwritten.  
                    #--- The write was done by set_local_ID so we just pass here.
                    print("Reading ID event")
                    pass
                else:
                    #--- A read was done before the local ID was set
                    self._ble.gatts_write(self._handle_readID, b'Missing ID')
            else:
                print("Read request on unexpected handle: ", value_handle)

    #---------------------------------------------------------
    #--- send
    #--- Helper function for when send long string has an error
    #--- because the config is not set.
    #---------------------------------------------------------
    def send(self, data):
        for conn_handle in self._connections:
            self._ble.gatts_notify(conn_handle, self._handle_config, data)

    #---------------------------------------------------------
    #--- Helper functions.
    #---------------------------------------------------------
    def is_connected(self):
        return len(self._connections) > 0

    def _advertise(self, interval_us=500000):
        print("Starting advertising")
        self._ble.gap_advertise(interval_us, adv_data=self._payload)


    #--------------------------------------------------------------
    #--- Callback setters for the writable characteristics.  The 
    #--- phone app (central) will write to these characteristics, 
    #--- and when it does, the corresponding callback will be called 
    #--- with the value that was written.
    #--------------------------------------------------------------
    def set_setLED_callback(self, callback):
        self._setLED_callback = callback

    def set_setBright_callback(self, callback):
        self._setBright_callback = callback

    def set_allOff_callback(self, callback):
        self._allOff_callback = callback

    def set_sceneSelect_callback(self, callback):
        self._sceneSelect_callback = callback

    def set_sceneSave_callback(self, callback):
        self._sceneSave_callback = callback

    def set_setCtrlType_callback(self, callback):
        self._setCtrlType_callback = callback

    def set_controllerName_callback(self, callback):
        self._controllerName_callback = callback

    def set_configWrite_callback(self, callback):
        self._configWrite_callback = callback


    #--------------------------------------------------------------
    #--- return_mac_bytes
    #--- This function gets the tuple of addr_type and addr of the
    #--- MAC from the config function.  It returns the raw bytes of
    #--- the address to be used as a unique ID.
    #--------------------------------------------------------------
    def return_mac_bytes(self):
        idTuple = self._ble.config('mac')
        raw_bytes = idTuple[1]
        return raw_bytes
    
    #--------------------------------------------------------------
    #--- set_local_ID
    #--- Take in the local ID string, save it and write it
    #--- to the config characteristic so it can be read by the app.
    #--------------------------------------------------------------
    def set_local_ID(self, idStr):
        self._local_ID_string_data = idStr
        self._ble.gatts_write(self._handle_readID, self._local_ID_string_data.encode('utf-8'))
        print("Local ID set: ", idStr)
            

    #--------------------------------------------------------------
    #--- set_long_string_data
    #--- Save the long config string data into a local variable
    #--- so that it is ready to be transmitted when the central 
    #--- reads the config characteristic.
    #--------------------------------------------------------------
    def set_long_string_data(self, long_string):
        #--- Set the long string data to be sent when the config characteristic is read.
        self._long_string_data = long_string
#        print("Long string (length: {} bytes)".format(len(long_string)))
#        print("Long string: ", self._long_string_data)


    #--------------------------------------------------------------
    #--- send_long_string
    #--- Send a long config message string by chunking it into pieces 
    #--- that fit within the BLE MTU and sending each chunk separately.
    #---
    #---    Args:
    #---        long_string: The string to send (will be encoded to bytes)
    #---        characteristic_handle: The characteristic handle to write to
    #---        chunk_size: Maximum bytes per chunk (default 240, leaving room for BLE overhead)
    #---    Returns:
    #---        True if all chunks sent successfully, False otherwise
    #---------------------------------------------------------------
    def send_long_string(self, long_string, characteristic_handle, chunk_size=240):

        if isinstance(long_string, str):
            data = long_string.encode('utf-8')
        else:
            data = long_string
        
        total_length = len(data)
        print("Peripheral thinks length is {} bytes".format(total_length))
        chunks_sent = 0
        
        try:
            for i in range(0, total_length, chunk_size):
                chunk = data[i:i + chunk_size]
#                print("Chunk to send: ", chunk)
                self._ble.gatts_write(characteristic_handle, chunk)
                
                # Notify all connected centrals of the data
                for conn_handle in self._connections:
                    self._ble.gatts_notify(conn_handle, characteristic_handle, chunk)
                
                chunks_sent += 1
                time.sleep(0.02)  # Small delay between chunks to avoid overwhelming the central
            
            print(f"Long string sent successfully in {chunks_sent} chunks ({total_length} bytes)")
            return True
            
        except Exception as e:
            print(f"Error sending long string: {e}")
            return False
