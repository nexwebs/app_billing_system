import { useState, useEffect } from 'react';
import { X, Download, Printer, ZoomIn, ZoomOut, CheckCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';

interface PDFViewerProps {
  pdfUrl: string;
  fileName: string;
  isOpen: boolean;
  onClose: () => void;
}

export function PDFViewer({ pdfUrl, fileName, isOpen, onClose }: PDFViewerProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [scale, setScale] = useState(1);
  const [showSuccess, setShowSuccess] = useState(false);

  useEffect(() => {
    if (isOpen && pdfUrl) {
      setLoading(true);
      setError(null);
      setShowSuccess(false);
      
      // Simular carga del PDF
      const timer = setTimeout(() => {
        setLoading(false);
      }, 500);
      
      return () => clearTimeout(timer);
    }
  }, [isOpen, pdfUrl]);

  const handleDownload = () => {
    const link = document.createElement('a');
    link.href = pdfUrl;
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    // Mostrar mensaje de éxito
    setShowSuccess(true);
    setTimeout(() => setShowSuccess(false), 2000);
  };

  const handlePrint = () => {
    const printWindow = window.open(pdfUrl, '_blank');
    if (printWindow) {
      printWindow.onload = () => {
        printWindow.print();
      };
    }
  };

  const zoomIn = () => setScale(prev => Math.min(prev + 0.1, 2));
  const zoomOut = () => setScale(prev => Math.max(prev - 0.1, 0.5));

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm">
      <div className="relative w-[95vw] h-[95vh] bg-white rounded-xl shadow-2xl overflow-hidden flex flex-col border border-gray-300">
        {/* Header - Barra de herramientas mejorada */}
        <div className="flex items-center justify-between px-4 py-3 bg-gradient-to-r from-gray-100 to-gray-200 border-b border-gray-300">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 bg-white px-3 py-1.5 rounded-lg border border-gray-300 shadow-sm">
              <span className="w-2.5 h-2.5 bg-green-500 rounded-full animate-pulse"></span>
              <h3 className="text-base font-semibold text-gray-800">
                {fileName}
              </h3>
            </div>
            <span className="text-sm text-gray-600 font-medium hidden sm:inline">
              Documento Electrónico SUNAT
            </span>
          </div>
          
          <div className="flex items-center gap-3">
            {/* Controles de zoom */}
            <div className="flex items-center gap-1 bg-white rounded-lg border border-gray-300 px-2 py-1 shadow-sm">
              <Button variant="ghost" size="sm" onClick={zoomOut} className="h-7 w-7 p-0 hover:bg-gray-100">
                <ZoomOut className="h-4 w-4 text-gray-600" />
              </Button>
              <span className="text-sm font-semibold min-w-[50px] text-center text-gray-700">{Math.round(scale * 100)}%</span>
              <Button variant="ghost" size="sm" onClick={zoomIn} className="h-7 w-7 p-0 hover:bg-gray-100">
                <ZoomIn className="h-4 w-4 text-gray-600" />
              </Button>
            </div>
            
            {/* Botón Descargar */}
            <Button 
              variant="outline" 
              size="sm" 
              onClick={handleDownload} 
              className="gap-2 bg-white hover:bg-blue-50 border-blue-200 hover:border-blue-300"
            >
              <Download className="h-4 w-4 text-blue-600" />
              <span className="hidden sm:inline">Descargar</span>
            </Button>
            
            {/* Botón Imprimir */}
            <Button 
              variant="outline" 
              size="sm" 
              onClick={handlePrint} 
              className="gap-2 bg-white hover:bg-gray-50"
            >
              <Printer className="h-4 w-4 text-gray-600" />
              <span className="hidden sm:inline">Imprimir</span>
            </Button>
            
            {/* BOTÓN CERRAR MEJORADO - Más visible */}
            <Button 
              variant="default" 
              size="sm" 
              onClick={onClose} 
              className="gap-2 bg-red-600 hover:bg-red-700 text-white shadow-md border-0"
            >
              <X className="h-4 w-4" />
              <span className="font-semibold">Cerrar</span>
            </Button>
          </div>
        </div>
        
        {/* Mensaje de éxito */}
        {showSuccess && (
          <div className="absolute top-16 left-1/2 transform -translate-x-1/2 z-10 bg-green-500 text-white px-4 py-2 rounded-lg shadow-lg flex items-center gap-2 animate-in fade-in slide-in-from-top-2">
            <CheckCircle className="h-5 w-5" />
            <span className="font-medium">¡PDF descargado exitosamente!</span>
          </div>
        )}
        
        {/* Área del PDF */}
        <div className="flex-1 bg-gray-300 overflow-auto p-4 sm:p-8 flex items-start justify-center">
          {loading ? (
            <div className="flex flex-col items-center justify-center h-full">
              <div className="animate-spin rounded-full h-14 w-14 border-b-3 border-blue-600 mb-4"></div>
              <p className="text-gray-700 font-medium text-lg">Cargando documento...</p>
            </div>
          ) : error ? (
            <div className="flex flex-col items-center justify-center h-full text-red-600 bg-white p-8 rounded-lg shadow-lg">
              <X className="h-12 w-12 mb-3" />
              <p className="text-lg font-semibold mb-2">Error al cargar el PDF</p>
              <p className="text-sm">{error}</p>
              <Button onClick={onClose} className="mt-4">Cerrar</Button>
            </div>
          ) : (
            <div 
              className="bg-white shadow-2xl transition-transform duration-200 origin-top"
              style={{ 
                transform: `scale(${scale})`,
                marginBottom: `${(scale - 1) * 400}px`
              }}
            >
              <iframe
                src={pdfUrl}
                className="w-[210mm] h-[297mm] border-0"
                style={{ minWidth: '210mm', minHeight: '297mm' }}
                title={fileName}
                onLoad={() => setLoading(false)}
                onError={() => {
                  setLoading(false);
                  setError('No se pudo cargar el documento');
                }}
              />
            </div>
          )}
        </div>
        
        {/* Footer - Información y botón de cerrar adicional */}
        <div className="px-4 py-3 bg-gray-100 border-t border-gray-300 flex justify-between items-center">
          <div className="text-xs text-gray-600">
            <span className="font-semibold">Documento oficial SUNAT</span> - Representación impresa del comprobante electrónico
          </div>
          
          {/* Botón cerrar adicional en el footer para mejor UX */}
          <Button 
            variant="outline" 
            size="sm" 
            onClick={onClose}
            className="gap-2 border-red-300 text-red-600 hover:bg-red-50 hover:text-red-700"
          >
            <X className="h-4 w-4" />
            Cerrar documento
          </Button>
        </div>
      </div>
    </div>
  );
}
