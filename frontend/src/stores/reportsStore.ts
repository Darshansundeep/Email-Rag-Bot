import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export type ReportFormat = 'pdf' | 'excel' | 'pptx'
export type ReportStatus = 'pending' | 'generating' | 'completed' | 'failed'

export interface ReportTemplate {
  id: string
  name: string
  description: string
  format: ReportFormat
  sections: string[]
}

export interface Report {
  id: string
  title: string
  description: string
  format: ReportFormat
  status: ReportStatus
  createdAt: string
  completedAt?: string
  queryId?: string
  connectionIds: string[]
  filePath?: string
  error?: string
}

export interface ReportsState {
  reports: Report[]
  templates: ReportTemplate[]
  selectedTemplateId: string | null
  isLoading: boolean
  isGenerating: boolean
  error: string | null
  
  // Actions
  setReports: (reports: Report[]) => void
  addReport: (report: Report) => void
  updateReport: (id: string, updates: Partial<Report>) => void
  deleteReport: (id: string) => void
  setTemplates: (templates: ReportTemplate[]) => void
  setSelectedTemplateId: (id: string | null) => void
  setLoading: (isLoading: boolean) => void
  setGenerating: (isGenerating: boolean) => void
  setError: (error: string | null) => void
  clearError: () => void
}

export const useReportsStore = create<ReportsState>()(
  persist(
    (set) => ({
      reports: [],
      templates: [
        {
          id: '1',
          name: 'Executive Summary',
          description: 'High-level overview of email analytics',
          format: 'pdf',
          sections: ['Overview', 'Key Metrics', 'Trends', 'Recommendations']
        },
        {
          id: '2',
          name: 'Detailed Analysis',
          description: 'Comprehensive email data analysis',
          format: 'excel',
          sections: ['Data Overview', 'Detailed Metrics', 'Raw Data', 'Charts']
        },
        {
          id: '3',
          name: 'Presentation Deck',
          description: 'Visual presentation of findings',
          format: 'pptx',
          sections: ['Introduction', 'Analysis', 'Findings', 'Conclusion']
        }
      ],
      selectedTemplateId: null,
      isLoading: false,
      isGenerating: false,
      error: null,
      
      setReports: (reports) => set({ reports }),
      
      addReport: (report) => set((state) => ({
        reports: [report, ...state.reports]
      })),
      
      updateReport: (id, updates) => set((state) => ({
        reports: state.reports.map((report) =>
          report.id === id ? { ...report, ...updates } : report
        )
      })),
      
      deleteReport: (id) => set((state) => ({
        reports: state.reports.filter((report) => report.id !== id)
      })),
      
      setTemplates: (templates) => set({ templates }),
      
      setSelectedTemplateId: (id) => set({ selectedTemplateId: id }),
      
      setLoading: (isLoading) => set({ isLoading }),
      
      setGenerating: (isGenerating) => set({ isGenerating }),
      
      setError: (error) => set({ error }),
      
      clearError: () => set({ error: null })
    }),
    {
      name: 'reports-storage',
      partialize: (state) => ({
        reports: state.reports
      })
    }
  )
)
