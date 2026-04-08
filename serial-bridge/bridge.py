#!/usr/bin/env python3
"""Serial-to-TCP broadcast bridge for MeshCore.
Multiple TCP clients connect; all receive serial data; writes are serialized."""
import logging
import os
import queue
import socket
import sys
import threading

import serial

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', stream=sys.stdout)
log = logging.getLogger('bridge')

SERIAL_PORT = os.getenv('SERIAL_PORT', '/dev/ttyUSB0')
BAUD_RATE   = int(os.getenv('BAUD_RATE', '115200'))
TCP_PORT    = int(os.getenv('TCP_PORT', '5000'))

clients      = []
clients_lock = threading.Lock()
write_queue  = queue.Queue()


def broadcast(data):
    with clients_lock:
        dead = []
        for conn in clients:
            try:
                conn.sendall(data)
            except OSError:
                dead.append(conn)
        for conn in dead:
            clients.remove(conn)


def handle_client(conn, addr):
    log.info(f'Client connected: {addr}')
    with clients_lock:
        clients.append(conn)
    try:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            write_queue.put(data)
    finally:
        with clients_lock:
            if conn in clients:
                clients.remove(conn)
        conn.close()
        log.info(f'Client disconnected: {addr}')


def serial_writer(ser):
    while True:
        data = write_queue.get()
        try:
            ser.write(data)
        except serial.SerialException as e:
            log.error(f'Serial write error: {e}')


def serial_reader(ser):
    while True:
        try:
            data = ser.read(1)
            if data:
                waiting = ser.in_waiting
                if waiting:
                    data += ser.read(waiting)
                broadcast(data)
        except serial.SerialException as e:
            log.error(f'Serial read error: {e}')
            break


def main():
    log.info(f'Opening {SERIAL_PORT} at {BAUD_RATE} baud')
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
    log.info(f'Serial open. Listening on TCP :{TCP_PORT}')

    threading.Thread(target=serial_reader, args=(ser,), daemon=True).start()
    threading.Thread(target=serial_writer, args=(ser,), daemon=True).start()

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('0.0.0.0', TCP_PORT))
    srv.listen(5)
    log.info('Ready for connections')

    while True:
        conn, addr = srv.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == '__main__':
    main()
