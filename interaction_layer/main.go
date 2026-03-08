package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strings"
	"sync"
	"time"
)

type interactionRequest struct {
	Service     string  `json:"service"`
	Source      string  `json:"source"`
	Command     string  `json:"command"`
	SessionHint *string `json:"session_hint"`
}

type interactionResponse struct {
	SessionID string `json:"session_id"`
	Behavior  string `json:"behavior"`
	Stage     int    `json:"stage"`
	Decision  string `json:"decision"`
	Response  string `json:"response"`
}

func main() {
	backendURL := envOrDefault("MAYA_BACKEND_URL", "http://localhost:8000/api/v1/interactions")
	sshListen := envOrDefault("MAYA_SSH_LISTEN", ":2222")
	httpListen := envOrDefault("MAYA_HTTP_LISTEN", ":8088")
	dbListen := envOrDefault("MAYA_DB_LISTEN", ":33060")

	log.Printf("MAYA interaction layer starting")
	log.Printf("Backend endpoint: %s", backendURL)

	var wg sync.WaitGroup
	wg.Add(3)

	go func() {
		defer wg.Done()
		if err := runFakeSSH(sshListen, backendURL); err != nil {
			log.Fatalf("fake ssh failed: %v", err)
		}
	}()

	go func() {
		defer wg.Done()
		if err := runFakeHTTP(httpListen, backendURL); err != nil {
			log.Fatalf("fake http failed: %v", err)
		}
	}()

	go func() {
		defer wg.Done()
		if err := runFakeDB(dbListen, backendURL); err != nil {
			log.Fatalf("fake db failed: %v", err)
		}
	}()

	wg.Wait()
}

func runFakeSSH(listenAddr, backendURL string) error {
	ln, err := net.Listen("tcp", listenAddr)
	if err != nil {
		return err
	}
	defer ln.Close()

	log.Printf("Fake SSH listening on %s", listenAddr)
	for {
		conn, err := ln.Accept()
		if err != nil {
			log.Printf("ssh accept error: %v", err)
			continue
		}
		go handleSSHConn(conn, backendURL)
	}
}

func handleSSHConn(conn net.Conn, backendURL string) {
	defer conn.Close()
	remote := conn.RemoteAddr().String()

	_, _ = conn.Write([]byte("SSH-2.0-OpenSSH_8.4p1 Debian-5+maya\r\n"))
	_, _ = conn.Write([]byte("Welcome to MAYA DMZ access node\r\n"))
	_, _ = conn.Write([]byte("maya@dmz:~$ "))

	scanner := bufio.NewScanner(conn)
	var sessionID *string

	for scanner.Scan() {
		line := strings.TrimSpace(scanner.Text())
		if line == "" {
			_, _ = conn.Write([]byte("maya@dmz:~$ "))
			continue
		}

		if line == "exit" || line == "quit" {
			_, _ = conn.Write([]byte("logout\r\n"))
			return
		}

		resp, err := sendInteraction(backendURL, interactionRequest{
			Service:     "ssh",
			Source:      remote,
			Command:     line,
			SessionHint: sessionID,
		})
		if err != nil {
			_, _ = conn.Write([]byte("temporary service degradation detected\r\n"))
			_, _ = conn.Write([]byte("maya@dmz:~$ "))
			continue
		}

		sessionID = &resp.SessionID
		text := strings.ReplaceAll(resp.Response, "\n", "\r\n")
		_, _ = conn.Write([]byte(text + "\r\n"))
		_, _ = conn.Write([]byte("maya@dmz:~$ "))
	}
}

func runFakeHTTP(listenAddr, backendURL string) error {
	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		remote := r.RemoteAddr
		path := r.URL.RequestURI()

		body := ""
		if r.Body != nil {
			raw, _ := io.ReadAll(io.LimitReader(r.Body, 2048))
			body = strings.TrimSpace(string(raw))
		}
		_ = r.Body.Close()

		command := fmt.Sprintf("%s %s", r.Method, path)
		if body != "" {
			command += " body=" + body
		}

		resp, err := sendInteraction(backendURL, interactionRequest{
			Service: "http",
			Source:  remote,
			Command: command,
		})
		if err != nil {
			w.WriteHeader(http.StatusServiceUnavailable)
			_, _ = w.Write([]byte("service unavailable"))
			return
		}

		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		_, _ = w.Write([]byte(renderDecoyPage(path, resp.Response, resp.Stage, resp.Behavior)))
	})

	server := &http.Server{
		Addr:         listenAddr,
		Handler:      mux,
		ReadTimeout:  5 * time.Second,
		WriteTimeout: 5 * time.Second,
	}

	log.Printf("Fake HTTP listening on %s", listenAddr)
	return server.ListenAndServe()
}

func renderDecoyPage(path, response string, stage int, behavior string) string {
	esc := strings.ReplaceAll(response, "<", "&lt;")
	esc = strings.ReplaceAll(esc, ">", "&gt;")

	return fmt.Sprintf(`<!doctype html>
<html><head><meta charset="utf-8"><title>MAYA Decoy</title></head>
<body style="font-family: monospace; background: #0b0f14; color: #d9e7ff; padding: 16px;">
<h2>MAYA Decoy Web Node</h2>
<p>route=%s stage=%d behavior=%s</p>
<pre>%s</pre>
</body></html>`, path, stage, behavior, esc)
}

func runFakeDB(listenAddr, backendURL string) error {
	ln, err := net.Listen("tcp", listenAddr)
	if err != nil {
		return err
	}
	defer ln.Close()

	log.Printf("Fake DB listening on %s", listenAddr)
	for {
		conn, err := ln.Accept()
		if err != nil {
			log.Printf("db accept error: %v", err)
			continue
		}
		go handleDBConn(conn, backendURL)
	}
}

func handleDBConn(conn net.Conn, backendURL string) {
	defer conn.Close()
	remote := conn.RemoteAddr().String()
	_, _ = conn.Write([]byte("MAYA-DB server 5.7-compatible (decoy)\n"))
	_, _ = conn.Write([]byte("db> "))

	scanner := bufio.NewScanner(conn)
	var sessionID *string
	for scanner.Scan() {
		query := strings.TrimSpace(scanner.Text())
		if query == "" {
			_, _ = conn.Write([]byte("db> "))
			continue
		}
		lower := strings.ToLower(query)
		if lower == "exit" || lower == "quit" || lower == "\\q" {
			_, _ = conn.Write([]byte("bye\n"))
			return
		}

		resp, err := sendInteraction(backendURL, interactionRequest{
			Service:     "db",
			Source:      remote,
			Command:     query,
			SessionHint: sessionID,
		})
		if err != nil {
			_, _ = conn.Write([]byte("ERROR 2000 (HY000): temporary backend fault\n"))
			_, _ = conn.Write([]byte("db> "))
			continue
		}

		sessionID = &resp.SessionID
		_, _ = conn.Write([]byte(resp.Response + "\n"))
		_, _ = conn.Write([]byte("db> "))
	}
}

func sendInteraction(url string, payload interactionRequest) (*interactionResponse, error) {
	body, err := json.Marshal(payload)
	if err != nil {
		return nil, err
	}

	client := &http.Client{Timeout: 4 * time.Second}
	req, err := http.NewRequest(http.MethodPost, url, bytes.NewBuffer(body))
	if err != nil {
		return nil, err
	}
	req.Header.Set("Content-Type", "application/json")

	resp, err := client.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	if resp.StatusCode >= 400 {
		raw, _ := io.ReadAll(resp.Body)
		return nil, fmt.Errorf("backend status=%d body=%s", resp.StatusCode, string(raw))
	}

	var out interactionResponse
	if err := json.NewDecoder(resp.Body).Decode(&out); err != nil {
		return nil, err
	}
	return &out, nil
}

func envOrDefault(key, fallback string) string {
	if value := strings.TrimSpace(os.Getenv(key)); value != "" {
		return value
	}
	return fallback
}
