package files

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"path/filepath"
	"strings"

	"github.com/gin-gonic/gin"
	"github.com/google/uuid"
)

func (h *Handler) Audit(c *gin.Context) {
	userID, fileID := c.GetString("user_id"), c.Param("id")
	var objectKey, mimeType string
	err := h.db.QueryRow(context.Background(),
		"SELECT object_key, mime_type FROM files WHERE id=$1 AND user_id=$2", fileID, userID,
	).Scan(&objectKey, &mimeType)
	if err != nil {
		c.JSON(http.StatusNotFound, gin.H{"error": "file not found"})
		return
	}
	body, _ := json.Marshal(map[string]string{"object_key": objectKey, "mime_type": mimeType})
	req, _ := http.NewRequestWithContext(c.Request.Context(), "POST", h.pythonURL+"/audit", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Internal-Key", h.internalAPIKey)
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		c.JSON(http.StatusBadGateway, gin.H{"error": "audit service unavailable"})
		return
	}
	defer resp.Body.Close()
	var result map[string]interface{}
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil || resp.StatusCode >= 300 {
		c.JSON(http.StatusBadGateway, gin.H{"error": "audit failed"})
		return
	}
	c.JSON(http.StatusOK, result)
}

// Clean creates a new cleaned file record. The original object is never overwritten.
func (h *Handler) Clean(c *gin.Context) {
	userID, fileID := c.GetString("user_id"), c.Param("id")
	var objectKey, mimeType, originalName string
	var sizeBytes int64
	err := h.db.QueryRow(context.Background(),
		"SELECT object_key, mime_type, original_name, size_bytes FROM files WHERE id=$1 AND user_id=$2",
		fileID, userID,
	).Scan(&objectKey, &mimeType, &originalName, &sizeBytes)
	if err != nil {
		c.JSON(http.StatusNotFound, gin.H{"error": "file not found"})
		return
	}

	newID := uuid.NewString()
	destinationKey := fmt.Sprintf("%s/%s%s", userID, newID, strings.ToLower(filepath.Ext(originalName)))
	body, _ := json.Marshal(map[string]string{
		"object_key": objectKey, "destination_key": destinationKey, "mime_type": mimeType,
	})
	req, _ := http.NewRequestWithContext(c.Request.Context(), "POST", h.pythonURL+"/clean", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Internal-Key", h.internalAPIKey)
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		c.JSON(http.StatusBadGateway, gin.H{"error": "cleaning service unavailable"})
		return
	}
	defer resp.Body.Close()
	var result map[string]interface{}
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil || resp.StatusCode >= 300 {
		c.JSON(http.StatusUnprocessableEntity, gin.H{"error": "cleaning failed"})
		return
	}
	metaJSON, _ := json.Marshal(result["metadata"])
	cleanName := strings.TrimSuffix(originalName, filepath.Ext(originalName)) + "-cleaned" + filepath.Ext(originalName)
	_, err = h.db.Exec(context.Background(),
		`INSERT INTO files (id, user_id, original_name, object_key, mime_type, size_bytes, metadata, created_at)
		 VALUES ($1,$2,$3,$4,$5,$6,$7,NOW())`,
		newID, userID, cleanName, destinationKey, mimeType, sizeBytes, string(metaJSON),
	)
	if err != nil {
		h.storage.Delete(c.Request.Context(), destinationKey)
		c.JSON(http.StatusInternalServerError, gin.H{"error": "could not save cleaned file record"})
		return
	}
	c.JSON(http.StatusCreated, gin.H{
		"file_id": newID, "name": cleanName, "mime": mimeType,
		"metadata": result["metadata"], "source_preserved": true,
		"cleaning_policy": result["cleaning_policy"],
	})
}
