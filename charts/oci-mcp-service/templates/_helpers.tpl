{{/*
OCI MCP Service Helm Chart — Helper Templates
*/}}

{{/*
Expand the name of the chart.
*/}}
{{- define "oci-mcp-service.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
*/}}
{{- define "oci-mcp-service.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "oci-mcp-service.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "oci-mcp-service.labels" -}}
helm.sh/chart: {{ include "oci-mcp-service.chart" . }}
{{ include "oci-mcp-service.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "oci-mcp-service.selectorLabels" -}}
app.kubernetes.io/name: {{ include "oci-mcp-service.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "oci-mcp-service.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "oci-mcp-service.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Create the service port
*/}}
{{- define "oci-mcp-service.servicePort" -}}
{{- default 8080 .Values.service.port }}
{{- end }}

{{/*
Create the metrics port
*/}}
{{- define "oci-mcp-service.metricsPort" -}}
{{- default 8080 .Values.observability.metrics.port }}
{{- end }}
