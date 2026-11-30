package gateway

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// Exhaust the six independent flags in the abstract protocol model (qa/Completion.lean).
// This is a differential check of the real HTTP parser, not a proof about its implementation.
func TestCompletionContractExhaustive(t *testing.T) {
	for mask := 0; mask < 64; mask++ {
		t.Run(fmt.Sprintf("%06b", mask), func(t *testing.T) {
			content, reasoning, finish := mask&1 != 0, mask&2 != 0, mask&4 != 0
			allow, usage, done := mask&8 != 0, mask&16 != 0, mask&32 != 0
			var events []string
			if content {
				events = append(events, `{"choices":[{"delta":{"content":"x"}}]}`)
			}
			if reasoning {
				events = append(events, `{"choices":[{"delta":{"reasoning":"y"}}]}`)
			}
			if finish {
				events = append(events, `{"choices":[{"delta":{},"finish_reason":"stop"}]}`)
			}
			if usage {
				events = append(events, `{"choices":[],"usage":{"total_tokens":2}}`)
			}
			if done {
				events = append(events, "[DONE]")
			}
			srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
				w.Header().Set("Content-Type", "text/event-stream")
				for _, event := range events {
					fmt.Fprintf(w, "data: %s\n\n", event)
				}
			}))
			defer srv.Close()
			client := New(srv.URL, "fixture", 5*time.Second)
			client.AllowIncomplete = allow
			got, err := client.ChatCompletionStream(context.Background(), ChatRequest{Model: "m"}, nil)
			var incomplete *IncompleteStreamError
			switch {
			case finish:
				if err != nil || got == nil || got.Incomplete || got.FinishReason != "stop" {
					t.Fatalf("complete: %+v, %v", got, err)
				}
			case !content && !reasoning:
				if err == nil || got != nil || errors.As(err, &incomplete) {
					t.Fatalf("empty error: %+v, %v", got, err)
				}
			case !allow:
				if !errors.As(err, &incomplete) || got != nil {
					t.Fatalf("incomplete error: %+v, %v", got, err)
				}
				end := "eof"
				if done {
					end = "done"
				}
				chars := 0
				if content {
					chars++
				}
				if reasoning {
					chars++
				}
				if incomplete.End != end || incomplete.Chars != chars {
					t.Fatalf("diagnostic: %+v", incomplete)
				}
			default:
				if err != nil || got == nil || !got.Incomplete || got.FinishReason != "" {
					t.Fatalf("allowed incomplete: %+v, %v", got, err)
				}
			}
			if got != nil {
				if got.Content != strings.Repeat("x", mask&1) || (got.Thinking == "y") != reasoning || (got.Usage != nil) != usage {
					t.Fatalf("payload: %+v", got)
				}
			}
		})
	}
}
