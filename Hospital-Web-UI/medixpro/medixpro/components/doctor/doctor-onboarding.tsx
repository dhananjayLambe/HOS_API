"use client"

import React from "react"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Checkbox } from "@/components/ui/checkbox"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from "@/components/ui/command"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { medicalCouncils } from "@/data/medicalCouncils"
import { DOBInput } from "@/components/date-input"
import { FileUpload } from "@/components/doctor/profile/shared/file-upload"
import { useToast } from "@/hooks/use-toast"
import Link from "next/link"

const CheckCircleIcon = () => (
  <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
    <path
      fillRule="evenodd"
      d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
      clipRule="evenodd"
    />
  </svg>
)

const UserIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
    />
  </svg>
)

const FileTextIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
    />
  </svg>
)

const ShieldIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
    />
  </svg>
)

const ArrowRightIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
  </svg>
)

const ArrowLeftIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
  </svg>
)

const AlertCircleIcon = () => (
  <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
    <path
      fillRule="evenodd"
      d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
      clipRule="evenodd"
    />
  </svg>
)

const ClockIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
    />
  </svg>
)

const MailIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
    />
  </svg>
)

const PhoneIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
    />
  </svg>
)

const StethoscopeIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547A1.934 1.934 0 014 17.5a3.5 3.5 0 003.5 3.5h.5a2 2 0 001.95-1.557l1.045-4.178a2 2 0 00.096-.42l.003-.032a6 6 0 013.834 0l.003.032c.017.14.06.28.096.42l1.045 4.178A2 2 0 0018 21h.5a3.5 3.5 0 003.5-3.5c0-.662-.164-1.288-.572-1.836z"
    />
  </svg>
)

const SparklesIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M5 3a2 2 0 00-2 2v2a2 2 0 002 2h2a2 2 0 002-2V5a2 2 0 00-2-2H5zM5 11a2 2 0 00-2 2v2a2 2 0 002 2h2a2 2 0 002-2v-2a2 2 0 00-2-2H5zM11 5a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V5zM11 13a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"
    />
  </svg>
)

const EditIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
    />
  </svg>
)

interface Clinic {
  id: string
  name: string
}

interface FormData {
  user: {
    username: string
    first_name: string
    last_name: string
    email: string
  }
  dob: string
  gender: string
  secondary_mobile_number: string
  digital_signature_consent: boolean
  government_ids: {
    aadhar_card_number: string
    pan_card_number: string
  }
  registration: {
    medical_registration_number: string
    medical_council: string
  }
  clinic_id: string // Moved clinic_id to root level
  terms_conditions_accepted: boolean
  data_storage_consent: boolean
}

interface ValidationErrors {
  [key: string]: string
}

interface RegistrationResponse {
  id: string
  user: {
    id: string
    username: string
    first_name: string
    last_name: string
    email: string
  }
  dob: string
  gender: string
  secondary_mobile_number: string
  digital_signature_consent: boolean
  terms_conditions_accepted: boolean
  data_storage_consent: boolean
  kyc_completed: boolean
  kyc_verified: boolean
  created_at: string
}

const steps = [
  { id: 1, title: "Personal Information", icon: UserIcon, description: "Basic details and contact information" },
  { id: 2, title: "Government IDs", icon: FileTextIcon, description: "Identity verification documents" },
  { id: 3, title: "Medical Registration", icon: ShieldIcon, description: "Professional credentials and consent" },
  { id: 4, title: "System & Compliance", icon: SparklesIcon, description: "Terms & conditions and data consent" },
  { id: 5, title: "Review & Submit", icon: CheckCircleIcon, description: "Review your information before submitting" },
]

export function DoctorOnboarding() {
  const router = useRouter()
  const [currentStep, setCurrentStep] = useState(1)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isSuccess, setIsSuccess] = useState(false)
  const [registrationData, setRegistrationData] = useState<RegistrationResponse | null>(null)
  const [errors, setErrors] = useState<ValidationErrors>({})
  const [clinics, setClinics] = useState<Clinic[]>([])
  const [isClinicsLoading, setIsClinicsLoading] = useState(false)
  const [clinicLoading, setClinicLoading] = useState(false)

  const [openMedicalCouncil, setOpenMedicalCouncil] = useState(false)
  const [openClinic, setOpenClinic] = useState(false)

  const [showErrorDialog, setShowErrorDialog] = useState(false)
  const [errorDialogMessage, setErrorDialogMessage] = useState("")
  const [errorDialogDetails, setErrorDialogDetails] = useState<string[]>([])

  const { toast } = useToast()

  const [kycFiles, setKycFiles] = useState<{
    aadhaar: File | null
    pan: File | null
    registration: File | null
  }>({
    aadhaar: null,
    pan: null,
    registration: null,
  })

  const [formData, setFormData] = useState<FormData>({
    user: {
      username: "",
      first_name: "",
      last_name: "",
      email: "",
    },
    dob: "",
    gender: "",
    secondary_mobile_number: "",
    digital_signature_consent: false,
    government_ids: {
      aadhar_card_number: "",
      pan_card_number: "",
    },
    registration: {
      medical_registration_number: "",
      medical_council: "",
    },
    clinic_id: "", // Moved to root level
    terms_conditions_accepted: false,
    data_storage_consent: false,
  })

  const fetchClinics = async () => {
    setIsClinicsLoading(true)
    try {
      const response = await fetch("/api/clinic/clinics-list")

      if (!response.ok) {
        setClinics([])
        return
      }

      const data = await response.json()

      if (data.success && Array.isArray(data.data)) {
        setClinics(data.data)
      } else {
        console.error("Invalid clinic data format:", data)
        setClinics([])
      }
    } catch (error) {
      console.error("Error fetching clinics:", error)
      setClinics([])
    } finally {
      setIsClinicsLoading(false)
    }
  }

  useEffect(() => {
    fetchClinics()
  }, [])

  const validateEmail = (email: string): boolean => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
    return emailRegex.test(email)
  }

  const validateMobile = (mobile: string): boolean => {
    const mobileRegex = /^[6-9]\d{9}$/
    return mobileRegex.test(mobile)
  }

  const validateAadhar = (aadhar: string): boolean => {
    const aadharRegex = /^\d{12}$/
    return aadharRegex.test(aadhar)
  }

  const validatePAN = (pan: string): boolean => {
    const panRegex = /^[A-Z]{5}[0-9]{4}[A-Z]{1}$/
    return panRegex.test(pan)
  }

  const validateStep = (step: number): boolean => {
    const newErrors: ValidationErrors = {}

    if (step === 1) {
      if (!formData.user.first_name.trim()) {
        newErrors.first_name = "First name is required"
      }

      if (!formData.user.last_name.trim()) {
        newErrors.last_name = "Last name is required"
      }

      if (!formData.user.username.trim()) {
        newErrors.username = "Mobile number is required"
      } else if (!validateMobile(formData.user.username)) {
        newErrors.username = "Please enter a valid 10-digit mobile number"
      }

      if (!formData.user.email.trim()) {
        newErrors.email = "Email address is required"
      } else if (!validateEmail(formData.user.email)) {
        newErrors.email = "Please enter a valid email address"
      }

      if (!formData.dob) {
        newErrors.dob = "Date of birth is required"
      }

      if (!formData.gender) {
        newErrors.gender = "Gender is required"
      }

      if (formData.secondary_mobile_number && !validateMobile(formData.secondary_mobile_number)) {
        newErrors.secondary_mobile_number = "Please enter a valid 10-digit mobile number"
      }
    }

    if (step === 2) {
      if (!formData.government_ids.aadhar_card_number.trim()) {
        newErrors.aadhar = "Aadhar card number is required"
      } else if (!validateAadhar(formData.government_ids.aadhar_card_number)) {
        newErrors.aadhar = "Please enter a valid 12-digit Aadhar number"
      }

      if (!formData.government_ids.pan_card_number.trim()) {
        newErrors.pan = "PAN card number is required"
      } else if (!validatePAN(formData.government_ids.pan_card_number)) {
        newErrors.pan = "Please enter a valid PAN number (e.g., ABCDE1234F)"
      }

      if (!kycFiles.aadhaar) {
        newErrors.aadhar_file = "Aadhaar card file is required"
      }
      if (!kycFiles.pan) {
        newErrors.pan_file = "PAN card file is required"
      }
    }

    if (step === 3) {
      if (!formData.registration.medical_registration_number.trim()) {
        newErrors.medical_registration = "Medical registration number is required"
      }

      if (!formData.registration.medical_council) {
        newErrors.medical_council = "Medical council is required"
      }

      if (!kycFiles.registration) {
        newErrors.registration_file = "Registration certificate is required"
      }
    }

    if (step === 4) {
      if (!formData.digital_signature_consent) {
        newErrors.digital_consent = "You must consent to use digital signatures"
      }

      if (!formData.terms_conditions_accepted) {
        newErrors.terms_conditions = "You must accept the terms and conditions"
      }

      if (!formData.data_storage_consent) {
        newErrors.data_storage = "You must consent to data storage and processing"
      }
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const updateFormData = (section: keyof FormData, field: string, value: any) => {
    setFormData((prev) => ({
      ...prev,
      [section]:
        typeof prev[section] === "object" && prev[section] !== null ? { ...prev[section], [field]: value } : value,
    }))

    const errorKey =
      section === "user" ? field : section === "government_ids" ? field : section === "registration" ? field : field
    if (errors[errorKey]) {
      setErrors((prev) => {
        const newErrors = { ...prev }
        delete newErrors[errorKey]
        return newErrors
      })
    }
  }

  const flattenErrors = (errors: any) => {
    const flatErrors: ValidationErrors = {}

    const helper = (obj: any, prefix = "") => {
      for (const key in obj) {
        if (Array.isArray(obj[key])) {
          // Map nested errors to form field names
          if (prefix === "user.") {
            flatErrors[key] = obj[key].join(" ")
          } else if (prefix === "government_ids.") {
            // Map government ID fields to form field names
            if (key === "aadhar_card_number") {
              flatErrors["aadhar"] = obj[key].join(" ")
            } else if (key === "pan_card_number") {
              flatErrors["pan"] = obj[key].join(" ")
            } else {
              flatErrors[key] = obj[key].join(" ")
            }
          } else if (prefix === "registration.") {
            // Map registration fields to form field names
            if (key === "medical_registration_number") {
              flatErrors["medical_registration"] = obj[key].join(" ")
            } else if (key === "medical_council") {
              flatErrors["medical_council"] = obj[key].join(" ")
            } else if (key === "clinic_id") {
              // Map clinic_id error
              flatErrors["clinic_id"] = obj[key].join(" ")
            } else {
              flatErrors[key] = obj[key].join(" ")
            }
          } else {
            flatErrors[prefix + key] = obj[key].join(" ")
          }
        } else if (typeof obj[key] === "object") {
          helper(obj[key], prefix + key + ".")
        } else {
          // Handle direct field errors and map them to form field names
          if (key === "digital_signature_consent") {
            flatErrors["digital_consent"] = obj[key]
          } else if (key === "terms_conditions_accepted") {
            flatErrors["terms_conditions"] = obj[key]
          } else if (key === "data_storage_consent") {
            flatErrors["data_storage"] = obj[key]
          } else {
            flatErrors[key] = obj[key]
          }
        }
      }
    }

    helper(errors)
    return flatErrors
  }
  const handleSubmit = async () => {
    if (!validateStep(2)) {
      setCurrentStep(2)
      return
    }
    if (!validateStep(3)) {
      setCurrentStep(3)
      return
    }

    setErrors({})
    setIsSubmitting(true)

    try {
      const payload = new FormData()
      payload.append("user", JSON.stringify(formData.user))
      payload.append("dob", formData.dob)
      payload.append("gender", formData.gender)
      payload.append("secondary_mobile_number", formData.secondary_mobile_number)
      payload.append("digital_signature_consent", String(formData.digital_signature_consent))
      payload.append("government_ids", JSON.stringify(formData.government_ids))
      payload.append("registration", JSON.stringify(formData.registration))
      payload.append("clinic_id", formData.clinic_id)
      payload.append("terms_conditions_accepted", String(formData.terms_conditions_accepted))
      payload.append("data_storage_consent", String(formData.data_storage_consent))
      if (kycFiles.pan) payload.append("pan_card_file", kycFiles.pan)
      if (kycFiles.aadhaar) payload.append("aadhar_card_file", kycFiles.aadhaar)
      if (kycFiles.registration) payload.append("registration_certificate", kycFiles.registration)

      const response = await fetch("/api/doctor/onboarding/phase1", {
        method: "POST",
        body: payload,
      })

      const result = await response.json()
      const created = result.status === "success" ? result.data : result

      if (response.ok && created?.id && created?.user) {
        setRegistrationData(created)
        setIsSuccess(true)
        const dataParam = encodeURIComponent(JSON.stringify(created))
        router.push(`/auth/register/doctor-registration/success?data=${dataParam}`)
      } else {

        if (result.errors) {
          const flatErrors = flattenErrors(result.errors)
          setErrors(flatErrors)

          const errorDetails = Object.entries(flatErrors).map(([field, message]) => `${field}: ${message}`)
          setErrorDialogMessage("Validation errors occurred. Please check the form and try again.")
          setErrorDialogDetails(errorDetails)
          setShowErrorDialog(true)

          // Show toast with error summary
          toast({
            variant: "destructive",
            title: "Registration Failed",
            description: "Please check the form for errors and try again.",
          })
        } else if (result.message) {
          setErrors({ submit: result.message })

          setErrorDialogMessage(result.message)
          setErrorDialogDetails([])
          setShowErrorDialog(true)

          // Show toast with specific error message
          toast({
            variant: "destructive",
            title: "Registration Failed",
            description: result.message,
          })
        } else {
          setErrors({ submit: "Registration failed. Please try again." })

          setErrorDialogMessage("Registration failed. Please try again.")
          setErrorDialogDetails([])
          setShowErrorDialog(true)

          // Show generic error toast
          toast({
            variant: "destructive",
            title: "Registration Failed",
            description: "Registration failed. Please try again.",
          })
        }
      }
    } catch (error) {
      console.error("❌ Network error:", error)
      setErrors({ submit: "Network error. Please check your connection and try again." })

      setErrorDialogMessage("Network error occurred")
      setErrorDialogDetails([
        "Please check your internet connection and try again.",
        "If the problem persists, contact support.",
      ])
      setShowErrorDialog(true)

      toast({
        variant: "destructive",
        title: "Network Error",
        description: "Please check your connection and try again.",
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  const nextStep = () => {
    if (validateStep(currentStep) && currentStep < steps.length) {
      setCurrentStep(currentStep + 1)
    }
  }

  const prevStep = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1)
      setErrors({}) // Clear errors when going back
    }
  }

  const startNewRegistration = () => {
    setIsSuccess(false)
    setRegistrationData(null)
    setCurrentStep(1)
    setErrors({})
    setKycFiles({ aadhaar: null, pan: null, registration: null })
    setFormData({
      user: {
        username: "",
        first_name: "",
        last_name: "",
        email: "",
      },
      dob: "",
      gender: "",
      secondary_mobile_number: "",
      digital_signature_consent: false,
      government_ids: {
        aadhar_card_number: "",
        pan_card_number: "",
      },
      registration: {
        medical_registration_number: "",
        medical_council: "",
      },
      clinic_id: "", // Moved to root level
      terms_conditions_accepted: false,
      data_storage_consent: false,
    })
  }

  const progress = (currentStep / steps.length) * 100

  const getClinicName = (clinicId: string) => {
    const clinic = clinics.find((c) => c.id === clinicId)
    return clinic ? clinic.name : "Not selected"
  }

  const getMedicalCouncilName = (councilValue: string) => {
    const council = medicalCouncils.find((c) => c.value === councilValue)
    return council ? council.label : councilValue
  }

  const getGenderLabel = (gender: string) => {
    const genderMap: { [key: string]: string } = {
      M: "Male",
      F: "Female",
      O: "Other",
    }
    return genderMap[gender] || gender
  }

  if (isSuccess && registrationData) {
    return (
      <div className="min-h-screen gradient-bg relative overflow-hidden">
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute top-10 sm:top-20 left-5 sm:left-10 w-20 sm:w-32 h-20 sm:h-32 bg-medical-blue/10 rounded-full blur-3xl animate-float"></div>
          <div
            className="absolute top-20 sm:top-40 right-10 sm:right-20 w-16 sm:w-24 h-16 sm:h-24 bg-success-green/10 rounded-full blur-2xl animate-float"
            style={{ animationDelay: "2s" }}
          ></div>
          <div
            className="absolute bottom-20 sm:bottom-32 left-1/4 w-24 sm:w-40 h-24 sm:h-40 bg-medical-teal/10 rounded-full blur-3xl animate-float"
            style={{ animationDelay: "4s" }}
          ></div>
        </div>

        <div className="container mx-auto px-3 sm:px-4 lg:px-6 py-4 sm:py-8 relative z-10">
          <Card className="max-w-4xl mx-auto glass-card animate-slide-up">
            <CardContent className="pt-6 sm:pt-12 pb-6 sm:pb-8 px-4 sm:px-6 lg:px-8">
              <div className="text-center space-y-4 sm:space-y-8">
                <div className="mx-auto w-20 sm:w-28 h-20 sm:h-28 medical-gradient rounded-full flex items-center justify-center shadow-2xl animate-pulse-slow">
                  <CheckCircleIcon />
                </div>

                <div className="space-y-2 sm:space-y-4">
                  <h1 className="text-2xl sm:text-4xl font-bold bg-gradient-to-r from-medical-blue to-medical-teal bg-clip-text text-transparent">
                    Registration Successful!
                  </h1>
                  <p className="text-base sm:text-xl text-muted-foreground max-w-2xl mx-auto text-balance px-4">
                    Welcome to our EMR platform, Your journey to digital healthcare begins now. Admin will verify your
                    documents within 24-48 hours.will notify you via email once the verification is complete.
                    {/* Welcome to our EMR platform, Dr. {registrationData.user.first_name}{" "}
                    {registrationData.user.last_name}. Your journey to digital healthcare begins now. */}
                  </p>
                </div>

                <div className="glass-card rounded-2xl p-4 sm:p-8 text-left space-y-4 sm:space-y-6 animate-fade-in">
                  <div className="flex items-center gap-3 mb-4 sm:mb-6">
                    <div className="w-8 sm:w-10 h-8 sm:h-10 medical-gradient rounded-lg flex items-center justify-center">
                      <FileTextIcon />
                    </div>
                    <h3 className="text-lg sm:text-xl font-semibold text-foreground">Registration Details</h3>
                  </div>

                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 sm:gap-6 text-sm">
                    <div className="space-y-2 sm:space-y-3 p-3 sm:p-4 bg-accent/30 rounded-xl">
                      <p className="text-muted-foreground font-medium text-xs sm:text-sm">Registration ID</p>
                      <p className="font-mono text-foreground break-all text-xs bg-background/50 p-2 rounded-lg">
                        {registrationData.id}
                      </p>
                    </div>
                    <div className="space-y-2 sm:space-y-3 p-3 sm:p-4 bg-accent/30 rounded-xl">
                      <p className="text-muted-foreground font-medium text-xs sm:text-sm">User ID</p>
                      <p className="font-mono text-foreground break-all text-xs bg-background/50 p-2 rounded-lg">
                        {registrationData.user.id}
                      </p>
                    </div>
                    <div className="space-y-2 sm:space-y-3 p-3 sm:p-4 bg-accent/30 rounded-xl">
                      <p className="text-muted-foreground font-medium text-xs sm:text-sm">Username</p>
                      <p className="font-semibold text-foreground text-sm">{registrationData.user.username}</p>
                    </div>
                    <div className="space-y-2 sm:space-y-3 p-3 sm:p-4 bg-accent/30 rounded-xl">
                      <p className="text-muted-foreground font-medium text-xs sm:text-sm">Email</p>
                      <p className="font-semibold text-foreground text-sm break-all">{registrationData.user.email}</p>
                    </div>
                    <div className="space-y-2 sm:space-y-3 p-3 sm:p-4 bg-accent/30 rounded-xl">
                      <p className="text-muted-foreground font-medium text-xs sm:text-sm">Registration Date</p>
                      <p className="font-semibold text-foreground text-sm">
                        {new Date(registrationData.created_at).toLocaleDateString("en-IN", {
                          year: "numeric",
                          month: "long",
                          day: "numeric",
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </p>
                    </div>
                    <div className="space-y-2 sm:space-y-3 p-3 sm:p-4 bg-accent/30 rounded-xl">
                      <p className="text-muted-foreground font-medium text-xs sm:text-sm">KYC Status</p>
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge
                          variant={registrationData.kyc_completed ? "default" : "secondary"}
                          className={`text-xs ${registrationData.kyc_completed ? "success-gradient text-white" : ""}`}
                        >
                          {registrationData.kyc_completed ? "Completed" : "Pending"}
                        </Badge>
                        {registrationData.kyc_verified ? (
                          <Badge className="success-gradient text-white text-xs">
                            <CheckCircleIcon />
                            <span className="ml-1">Verified</span>
                          </Badge>
                        ) : (
                          <Badge variant="outline" className="border-warning-amber text-warning-amber text-xs">
                            <ClockIcon />
                            <span className="ml-1">Pending Verification</span>
                          </Badge>
                        )}
                      </div>
                    </div>
                  </div>
                </div>

                <div
                  className="glass-card rounded-2xl p-4 sm:p-8 border border-medical-blue/20 animate-fade-in"
                  style={{ animationDelay: "0.2s" }}
                >
                  <div className="flex items-center gap-3 mb-4 sm:mb-6">
                    <div className="w-8 sm:w-10 h-8 sm:h-10 bg-info-cyan/20 rounded-lg flex items-center justify-center">
                      <SparklesIcon />
                    </div>
                    <h3 className="text-lg sm:text-xl font-semibold text-foreground">What's Next?</h3>
                  </div>
                  <div className="space-y-4 sm:space-y-6 text-left">
                    <div className="flex items-start gap-3 sm:gap-4 p-3 sm:p-4 bg-gradient-to-r from-medical-blue/5 to-transparent rounded-xl">
                      <div className="w-8 sm:w-10 h-8 sm:h-10 medical-gradient rounded-lg flex items-center justify-center flex-shrink-0">
                        <MailIcon />
                      </div>
                      <div>
                        <p className="font-semibold text-foreground mb-1 text-sm sm:text-base">Check Your Email</p>
                        <p className="text-muted-foreground text-xs sm:text-sm">
                          We've sent a verification email to {registrationData.user.email}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3 sm:gap-4 p-3 sm:p-4 bg-gradient-to-r from-warning-amber/5 to-transparent rounded-xl">
                      <div className="w-8 sm:w-10 h-8 sm:h-10 bg-warning-amber/20 rounded-lg flex items-center justify-center flex-shrink-0">
                        <ClockIcon />
                      </div>
                      <div>
                        <p className="font-semibold text-foreground mb-1 text-sm sm:text-base">KYC Verification</p>
                        <p className="text-muted-foreground text-xs sm:text-sm">
                          Our team will verify your documents within 24-48 hours
                        </p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3 sm:gap-4 p-3 sm:p-4 bg-gradient-to-r from-success-green/5 to-transparent rounded-xl">
                      <div className="w-8 sm:w-10 h-8 sm:h-10 success-gradient rounded-lg flex items-center justify-center flex-shrink-0">
                        <PhoneIcon />
                      </div>
                      <div>
                        <p className="font-semibold text-foreground mb-1 text-sm sm:text-base">Account Activation</p>
                        <p className="text-muted-foreground text-xs sm:text-sm">
                          You'll receive an SMS once your account is activated
                        </p>
                      </div>
                    </div>
                  </div>
                </div>

                <div
                  className="glass-card rounded-2xl p-4 sm:p-8 border border-medical-blue/20 animate-fade-in"
                  style={{ animationDelay: "0.2s" }}
                >
                  <div className="flex items-center gap-3 mb-4 sm:mb-6">
                    <div className="w-8 sm:w-10 h-8 sm:h-10 bg-info-cyan/20 rounded-lg flex items-center justify-center">
                      <SparklesIcon />
                    </div>
                    <h3 className="text-lg sm:text-xl font-semibold text-foreground">What's Next?</h3>
                  </div>
                  <div className="space-y-4 sm:space-y-6 text-left">
                    <div className="flex items-start gap-3 sm:gap-4 p-3 sm:p-4 bg-gradient-to-r from-medical-blue/5 to-transparent rounded-xl">
                      <div className="w-8 sm:w-10 h-8 sm:h-10 medical-gradient rounded-lg flex items-center justify-center flex-shrink-0">
                        <MailIcon />
                      </div>
                      <div>
                        <p className="font-semibold text-foreground mb-1 text-sm sm:text-base">Check Your Email</p>
                        <p className="text-muted-foreground text-xs sm:text-sm">
                          We've sent a verification email to {registrationData.user.email}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3 sm:gap-4 p-3 sm:p-4 bg-gradient-to-r from-warning-amber/5 to-transparent rounded-xl">
                      <div className="w-8 sm:w-10 h-8 sm:h-10 bg-warning-amber/20 rounded-lg flex items-center justify-center flex-shrink-0">
                        <ClockIcon />
                      </div>
                      <div>
                        <p className="font-semibold text-foreground mb-1 text-sm sm:text-base">KYC Verification</p>
                        <p className="text-muted-foreground text-xs sm:text-sm">
                          Our team will verify your documents within 24-48 hours
                        </p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3 sm:gap-4 p-3 sm:p-4 bg-gradient-to-r from-success-green/5 to-transparent rounded-xl">
                      <div className="w-8 sm:w-10 h-8 sm:h-10 success-gradient rounded-lg flex items-center justify-center flex-shrink-0">
                        <PhoneIcon />
                      </div>
                      <div>
                        <p className="font-semibold text-foreground mb-1 text-sm sm:text-base">Account Activation</p>
                        <p className="text-muted-foreground text-xs sm:text-sm">
                          You'll receive an SMS once your account is activated
                        </p>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="text-center pt-4 sm:pt-6 border-t border-border/50">
                  <p className="text-xs sm:text-sm text-muted-foreground leading-relaxed px-4">
                    Need help? Contact our support team at{" "}
                    <a
                      href="mailto:support@emr-platform.com"
                      className="text-medical-blue hover:text-medical-blue-light transition-colors font-medium"
                    >
                      support@emr-platform.com
                    </a>{" "}
                    or call{" "}
                    <a
                      href="tel:+911234567890"
                      className="text-medical-blue hover:text-medical-blue-light transition-colors font-medium"
                    >
                      +91 12345 67890
                    </a>
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen gradient-bg relative overflow-hidden">
      <AlertDialog open={showErrorDialog} onOpenChange={setShowErrorDialog}>
        <AlertDialogContent className="max-w-lg border-destructive/20 bg-gradient-to-br from-background via-background to-destructive/5">
          <AlertDialogHeader>
            <div className="flex items-start justify-between gap-4 mb-4">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 bg-gradient-to-br from-destructive/20 to-destructive/10 rounded-xl flex items-center justify-center shadow-lg">
                  <AlertCircleIcon />
                </div>
                <div>
                  <AlertDialogTitle className="text-2xl font-bold text-foreground mb-1">
                    Registration Failed
                  </AlertDialogTitle>
                  <p className="text-sm text-muted-foreground">Please review the errors below</p>
                </div>
              </div>
              <button
                onClick={() => setShowErrorDialog(false)}
                className="w-8 h-8 rounded-lg hover:bg-accent/50 flex items-center justify-center transition-colors"
                aria-label="Close dialog"
              >
                <svg className="w-5 h-5 text-muted-foreground" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <AlertDialogDescription className="text-base text-foreground/80 leading-relaxed">
              {errorDialogMessage}
            </AlertDialogDescription>
          </AlertDialogHeader>

          {errorDialogDetails.length > 0 && (
            <div className="my-4 p-5 bg-gradient-to-br from-destructive/10 to-destructive/5 rounded-xl border border-destructive/20 shadow-sm">
              <div className="flex items-center gap-2 mb-3">
                <div className="w-5 h-5 rounded-full bg-destructive/20 flex items-center justify-center">
                  <svg className="w-3 h-3 text-destructive" fill="currentColor" viewBox="0 0 20 20">
                    <path
                      fillRule="evenodd"
                      d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1H9z"
                      clipRule="evenodd"
                    />
                  </svg>
                </div>
                <p className="text-sm font-semibold text-destructive">Error Details</p>
              </div>
              <ul className="space-y-2">
                {errorDialogDetails.map((detail, index) => (
                  <li key={index} className="flex items-start gap-3 text-sm">
                    <span className="w-1.5 h-1.5 rounded-full bg-destructive/60 mt-2 flex-shrink-0"></span>
                    <span className="text-foreground/70 leading-relaxed">{detail}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="bg-gradient-to-r from-blue-50/50 to-purple-50/50 dark:from-blue-950/20 dark:to-purple-950/20 p-4 rounded-xl border border-border/50">
            <div className="flex items-start gap-3">
              <div className="w-5 h-5 rounded-full bg-blue-500/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                <svg className="w-3 h-3 text-blue-600 dark:text-blue-400" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fillRule="evenodd"
                    d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
              <div>
                <p className="text-sm font-medium text-foreground mb-1">What to do next?</p>
                <p className="text-xs text-muted-foreground leading-relaxed">
                  Close this dialog to review and correct the highlighted fields in the form, then try submitting again.
                </p>
              </div>
            </div>
          </div>

          <AlertDialogFooter className="mt-6">
            <AlertDialogAction
              onClick={() => setShowErrorDialog(false)}
              className="w-full  bg-purple-600 from-destructive to-destructive/90 hover:from-destructive/90 hover:to-destructive/80 text-black shadow-lg hover:shadow-xl transition-all duration-300"
            >
              Close and Fix Errors
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-10 sm:top-20 left-5 sm:left-10 w-20 sm:w-32 h-20 sm:h-32 bg-medical-blue/10 rounded-full blur-3xl animate-float"></div>
        <div
          className="absolute top-20 sm:top-40 right-10 sm:right-20 w-16 sm:w-24 h-16 sm:h-24 bg-success-green/10 rounded-full blur-2xl animate-float"
          style={{ animationDelay: "2s" }}
        ></div>
        <div
          className="absolute bottom-20 sm:bottom-32 left-1/4 w-24 sm:w-40 h-24 sm:h-40 bg-medical-teal/10 rounded-full blur-3xl animate-float"
          style={{ animationDelay: "4s" }}
        ></div>
        <div
          className="absolute top-1/2 right-5 sm:right-10 w-16 sm:w-20 h-16 sm:h-20 bg-info-cyan/10 rounded-full blur-2xl animate-float"
          style={{ animationDelay: "1s" }}
        ></div>
      </div>

      <div className="container mx-auto px-3 sm:px-4 lg:px-6 py-3 sm:py-6 relative z-10">
        <div className="max-w-4xl mx-auto mb-4 sm:mb-8 animate-slide-up">
          <div className="glass-card rounded-2xl p-4 sm:p-6">
            <div className="flex items-center justify-between mb-3 sm:mb-4">
              {steps.map((step, index) => {
                const StepIcon = step.icon
                const isCompleted = currentStep > step.id
                const isCurrent = currentStep === step.id

                return (
                  <div key={step.id} className="flex items-center">
                    <div
                      className={`
                      flex items-center justify-center w-10 sm:w-12 h-10 sm:h-12 rounded-xl border-2 transition-all duration-300 shadow-lg
                      ${
                        isCompleted
                          ? "medical-gradient border-transparent text-white shadow-medical-blue/25"
                          : isCurrent
                            ? "border-medical-blue text-medical-blue bg-medical-blue/10 shadow-medical-blue/20"
                            : "border-muted text-muted-foreground bg-background/50"
                      }
                    `}
                    >
                      {isCompleted ? <CheckCircleIcon /> : <StepIcon />}
                    </div>
                    {index < steps.length - 1 && (
                      <div
                        className={`
                        w-12 sm:w-20 h-1 mx-2 sm:mx-3 rounded-full transition-all duration-500
                        ${isCompleted ? "medical-gradient" : "bg-border"}
                      `}
                      />
                    )}
                  </div>
                )
              })}
            </div>
            <Progress value={progress} className="h-2 mb-2 sm:mb-3" />
            <div className="flex justify-between">
              {steps.map((step) => (
                <div key={step.id} className="text-center max-w-[100px] sm:max-w-[120px]">
                  <p
                    className={`
                    text-xs sm:text-sm font-semibold mb-1
                    ${currentStep >= step.id ? "text-foreground" : "text-muted-foreground"}
                  `}
                  >
                    {step.title}
                  </p>
                  <p className="text-xs text-muted-foreground text-balance hidden sm:block">{step.description}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        <Card className="max-w-4xl mx-auto glass-card animate-slide-up" style={{ animationDelay: "0.2s" }}>
          <CardHeader className="text-center pb-3 sm:pb-4 px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-center gap-2 sm:gap-3 mb-2">
              <div className="w-6 sm:w-8 h-6 sm:h-8 medical-gradient rounded-lg flex items-center justify-center">
                {React.createElement(steps[currentStep - 1].icon, { className: "w-3 sm:w-4 h-3 sm:h-4 text-white" })}
              </div>
              <CardTitle className="text-xl sm:text-2xl font-bold text-foreground">
                {steps[currentStep - 1].title}
              </CardTitle>
            </div>
            <CardDescription className="text-sm sm:text-base text-muted-foreground max-w-2xl mx-auto text-balance px-2">
              {steps[currentStep - 1].description}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 sm:space-y-6 px-4 sm:px-6 lg:px-8 pb-6 sm:pb-8">
            {errors.submit && (
              <Alert variant="destructive" className="border-destructive/50 bg-destructive/5">
                <AlertCircleIcon />
                <AlertDescription className="text-sm sm:text-base">{errors.submit}</AlertDescription>
              </Alert>
            )}

            {currentStep === 1 && (
              <div className="space-y-3 sm:space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="first_name" className="text-sm font-medium">
                      First Name *
                    </Label>
                    <Input
                      id="first_name"
                      value={formData.user.first_name}
                      onChange={(e) => updateFormData("user", "first_name", e.target.value)}
                      placeholder="Enter your first name"
                      className={`h-11 sm:h-12 ${errors.first_name ? "border-destructive" : ""}`}
                      required
                      aria-invalid={!!errors.first_name}
                      aria-describedby={errors.first_name ? "first_name-error" : undefined}
                    />
                    {errors.first_name && (
                      <p id="first_name-error" className="text-sm text-destructive text-red-500">
                        {errors.first_name}
                      </p>
                    )}
                    {!errors.first_name && (
                      <p className="text-xs text-muted-foreground">Enter your first name as per official documents.</p>
                    )}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="last_name" className="text-sm font-medium">
                      Last Name *
                    </Label>
                    <Input
                      id="last_name"
                      value={formData.user.last_name}
                      onChange={(e) => updateFormData("user", "last_name", e.target.value)}
                      placeholder="Enter your last name"
                      className={`h-11 sm:h-12 ${errors.last_name ? "border-destructive" : ""}`}
                      required
                      aria-invalid={!!errors.last_name}
                      aria-describedby={errors.last_name ? "last_name-error" : undefined}
                    />
                    {errors.last_name && (
                      <p id="last_name-error" className="text-sm text-destructive text-red-500">
                        {errors.last_name}
                      </p>
                    )}
                    {!errors.last_name && (
                      <p className="text-xs text-muted-foreground">Enter your last name as per official documents.</p>
                    )}
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="username" className="text-sm font-medium">
                    Mobile Number (Username) *
                  </Label>
                  <Input
                    id="username"
                    value={formData.user.username}
                    onChange={(e) => updateFormData("user", "username", e.target.value)}
                    placeholder="Enter your mobile number"
                    className={`h-11 sm:h-12 ${errors.username ? "border-destructive" : ""}`}
                    required
                    aria-invalid={!!errors.username}
                    aria-describedby={errors.username ? "username-error" : undefined}
                  />
                  {errors.username && (
                    <p id="username-error" className="text-sm text-destructive text-red-500">
                      {errors.username}
                    </p>
                  )}
                  {!errors.username && (
                    <p className="text-xs text-muted-foreground">10-digit mobile number starting with 6-9.</p>
                  )}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="email" className="text-sm font-medium">
                    Email Address *
                  </Label>
                  <Input
                    id="email"
                    type="email"
                    value={formData.user.email}
                    onChange={(e) => updateFormData("user", "email", e.target.value)}
                    placeholder="Enter your email address"
                    className={`h-11 sm:h-12 ${errors.email ? "border-destructive" : ""}`}
                    required
                    aria-invalid={!!errors.email}
                    aria-describedby={errors.email ? "email-error" : undefined}
                  />
                  {errors.email && (
                    <p id="email-error" className="text-sm text-destructive text-red-500">
                      {errors.email}
                    </p>
                  )}
                  {!errors.email && (
                    <p className="text-xs text-muted-foreground">We'll use this for all communications.</p>
                  )}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
                  <DOBInput
                    value={formData.dob}
                    onChange={(value) => setFormData((prev) => ({ ...prev, dob: value }))}
                    error={errors.dob}
                    required
                  />
                  <div className="space-y-2">
                    <Label htmlFor="gender" className="text-sm font-medium">
                      Gender *
                    </Label>
                    <Select
                      value={formData.gender}
                      onValueChange={(value) => {
                        setFormData((prev) => ({ ...prev, gender: value }))
                        if (errors.gender) {
                          setErrors((prev) => {
                            const newErrors = { ...prev }
                            delete newErrors.gender
                            return newErrors
                          })
                        }
                      }}
                    >
                      <SelectTrigger
                        className={`h-11 sm:h-12 ${errors.gender ? "border-destructive" : ""}`}
                        aria-invalid={!!errors.gender}
                        aria-describedby={errors.gender ? "gender-error" : undefined}
                      >
                        <SelectValue placeholder="Select gender" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="M">Male</SelectItem>
                        <SelectItem value="F">Female</SelectItem>
                        <SelectItem value="O">Other</SelectItem>
                      </SelectContent>
                    </Select>
                    {errors.gender && (
                      <p id="gender-error" className="text-sm text-destructive text-red-500">
                        {errors.gender}
                      </p>
                    )}
                    {!errors.gender && <p className="text-xs text-muted-foreground">Select your gender.</p>}
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="secondary_mobile" className="text-sm font-medium">
                    Secondary Mobile Number
                  </Label>
                  <Input
                    id="secondary_mobile"
                    value={formData.secondary_mobile_number}
                    onChange={(e) => setFormData((prev) => ({ ...prev, secondary_mobile_number: e.target.value }))}
                    placeholder="Enter secondary mobile number (optional)"
                    className={`h-11 sm:h-12 ${errors.secondary_mobile_number ? "border-destructive" : ""}`}
                    aria-invalid={!!errors.secondary_mobile_number}
                    aria-describedby={errors.secondary_mobile_number ? "secondary_mobile-error" : undefined}
                  />
                  {errors.secondary_mobile_number && (
                    <p id="secondary_mobile-error" className="text-sm text-destructive text-red-500">
                      {errors.secondary_mobile_number}
                    </p>
                  )}
                  {!errors.secondary_mobile_number && (
                    <p className="text-xs text-muted-foreground">Optional alternate contact number.</p>
                  )}
                </div>
              </div>
            )}

            {currentStep === 2 && (
              <div className="space-y-4 sm:space-y-6">
                <div className="bg-accent/50 p-3 sm:p-4 rounded-lg">
                  <h3 className="font-semibold text-foreground mb-2 text-sm sm:text-base">Identity Verification</h3>
                  <p className="text-xs sm:text-sm text-muted-foreground">
                    Please provide your government ID numbers for identity verification. All information is encrypted
                    and stored securely.
                  </p>
                </div>

                <div className="space-y-4 p-4 border border-border/50 rounded-lg bg-card/50">
                  <h4 className="font-semibold text-foreground text-sm sm:text-base flex items-center gap-2">
                    <div className="w-6 h-6 bg-blue-100 rounded-full flex items-center justify-center">
                      <span className="text-blue-600 text-xs font-bold">A</span>
                    </div>
                    Aadhar Card Details
                  </h4>

                  <div className="space-y-3">
                    <div className="space-y-2">
                      <Label htmlFor="aadhar" className="text-sm font-medium">
                        Aadhar Card Number *
                      </Label>
                      <Input
                        id="aadhar"
                        value={formData.government_ids.aadhar_card_number}
                        onChange={(e) => updateFormData("government_ids", "aadhar_card_number", e.target.value)}
                        placeholder="Enter your 12-digit Aadhar number"
                        maxLength={12}
                        className={`h-11 sm:h-12 ${errors.aadhar ? "border-destructive" : ""}`}
                        required
                        aria-invalid={!!errors.aadhar}
                        aria-describedby={errors.aadhar ? "aadhar-error" : undefined}
                      />
                      {errors.aadhar && (
                        <p id="aadhar-error" className="text-sm text-destructive text-red-500">
                          {errors.aadhar}
                        </p>
                      )}
                      {!errors.aadhar && (
                        <p className="text-xs text-muted-foreground">
                          Enter 12-digit Aadhar number without spaces or dashes
                        </p>
                      )}
                    </div>
                    <FileUpload
                      label="Aadhaar card file *"
                      accept=".pdf,.jpg,.jpeg,.png"
                      maxSize={2 * 1024 * 1024}
                      currentFile={kycFiles.aadhaar?.name}
                      onFileSelect={(file) => {
                        setKycFiles((prev) => ({ ...prev, aadhaar: file }))
                        if (errors.aadhar_file) {
                          setErrors((prev) => {
                            const next = { ...prev }
                            delete next.aadhar_file
                            return next
                          })
                        }
                      }}
                    />
                    {errors.aadhar_file ? <p className="text-sm text-destructive text-red-500">{errors.aadhar_file}</p> : null}
                    <p className="text-xs text-muted-foreground">Upload PDF, JPG, JPEG, or PNG up to 2MB.</p>
                  </div>
                </div>

                <div className="space-y-4 p-4 border border-border/50 rounded-lg bg-card/50">
                  <h4 className="font-semibold text-foreground text-sm sm:text-base flex items-center gap-2">
                    <div className="w-6 h-6 bg-green-100 rounded-full flex items-center justify-center">
                      <span className="text-green-600 text-xs font-bold">P</span>
                    </div>
                    PAN Card Details
                  </h4>

                  <div className="space-y-3">
                    <div className="space-y-2">
                      <Label htmlFor="pan" className="text-sm font-medium">
                        PAN Card Number *
                      </Label>
                      <Input
                        id="pan"
                        value={formData.government_ids.pan_card_number}
                        onChange={(e) =>
                          updateFormData("government_ids", "pan_card_number", e.target.value.toUpperCase())
                        }
                        placeholder="Enter your PAN number (e.g., ABCDE1234F)"
                        maxLength={10}
                        className={`h-11 sm:h-12 ${errors.pan ? "border-destructive" : ""}`}
                        required
                        aria-invalid={!!errors.pan}
                        aria-describedby={errors.pan ? "pan-error" : undefined}
                      />
                      {errors.pan && (
                        <p id="pan-error" className="text-sm text-destructive text-red-500">
                          {errors.pan}
                        </p>
                      )}
                      {!errors.pan && (
                        <p className="text-xs text-muted-foreground">
                          Enter 10-character PAN number (5 letters + 4 digits + 1 letter)
                        </p>
                      )}
                    </div>
                    <FileUpload
                      label="PAN card file *"
                      accept=".pdf,.jpg,.jpeg,.png"
                      maxSize={2 * 1024 * 1024}
                      currentFile={kycFiles.pan?.name}
                      onFileSelect={(file) => {
                        setKycFiles((prev) => ({ ...prev, pan: file }))
                        if (errors.pan_file) {
                          setErrors((prev) => {
                            const next = { ...prev }
                            delete next.pan_file
                            return next
                          })
                        }
                      }}
                    />
                    {errors.pan_file ? <p className="text-sm text-destructive text-red-500">{errors.pan_file}</p> : null}
                    <p className="text-xs text-muted-foreground">Upload PDF, JPG, JPEG, or PNG up to 2MB.</p>
                  </div>
                </div>

                <div className="bg-blue-50 border border-blue-200 p-3 sm:p-4 rounded-lg">
                  <div className="flex items-start gap-3">
                    <ShieldIcon />
                    <div>
                      <h5 className="font-semibold text-blue-900 text-sm">Security & Privacy</h5>
                      <p className="text-xs text-blue-700 mt-1">
                        All information is encrypted using AES-256 encryption and stored securely. Your personal
                        information is protected according to data privacy regulations.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {currentStep === 3 && (
              <div className="space-y-3 sm:space-y-4">
                <div className="bg-medical-blue/10 p-3 sm:p-4 rounded-lg border border-medical-blue/20">
                  <h3 className="font-semibold text-foreground mb-2 text-sm sm:text-base">Professional Credentials</h3>
                  <p className="text-xs sm:text-sm text-muted-foreground">
                    Provide your medical registration details to verify your professional credentials.
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="medical_registration" className="text-sm font-medium">
                    Medical Registration Number *
                  </Label>
                  <Input
                    id="medical_registration"
                    value={formData.registration.medical_registration_number}
                    onChange={(e) => updateFormData("registration", "medical_registration_number", e.target.value)}
                    placeholder="Enter your medical registration number"
                    className={`h-11 sm:h-12 ${errors.medical_registration ? "border-destructive" : ""}`}
                    required
                    aria-invalid={!!errors.medical_registration}
                    aria-describedby={errors.medical_registration ? "medical_registration-error" : undefined}
                  />
                  {errors.medical_registration && (
                    <p id="medical_registration-error" className="text-sm text-destructive text-red-500">
                      {errors.medical_registration}
                    </p>
                  )}
                  {!errors.medical_registration && (
                    <p className="text-xs text-muted-foreground">Your unique medical registration number.</p>
                  )}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="medical_council" className="text-sm font-medium">
                    Medical Council *
                  </Label>
                  <Popover open={openMedicalCouncil} onOpenChange={setOpenMedicalCouncil}>
                    <PopoverTrigger asChild>
                      <Button
                        variant="outline"
                        role="combobox"
                        aria-expanded={openMedicalCouncil}
                        className={`h-11 sm:h-12 w-full justify-between ${errors.medical_council ? "border-destructive" : ""}`}
                        aria-invalid={!!errors.medical_council}
                        aria-describedby={errors.medical_council ? "medical_council-error" : undefined}
                      >
                        {formData.registration.medical_council
                          ? medicalCouncils.find((council) => council.value === formData.registration.medical_council)
                              ?.label
                          : "Search and select your medical council..."}
                        <svg
                          className="ml-2 h-4 w-4 shrink-0 opacity-50"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                        </svg>
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent className="w-full p-0 bg-gray-100" align="start">
                      <Command>
                        <CommandInput placeholder="Type to search medical councils..." />
                        <CommandList>
                          <CommandEmpty>No medical council found.</CommandEmpty>
                          <CommandGroup>
                            {medicalCouncils.map((council) => (
                              <CommandItem
                                key={council.value}
                                value={council.label}
                                onSelect={() => {
                                  updateFormData("registration", "medical_council", council.value)
                                  setOpenMedicalCouncil(false)
                                  if (errors.medical_council) {
                                    setErrors((prev) => {
                                      const newErrors = { ...prev }
                                      delete newErrors.medical_council
                                      return newErrors
                                    })
                                  }
                                }}
                              >
                                <svg
                                  className={`mr-2 h-4 w-4 ${
                                    formData.registration.medical_council === council.value
                                      ? "opacity-100"
                                      : "opacity-0"
                                  }`}
                                  fill="currentColor"
                                  viewBox="0 0 20 20"
                                >
                                  <path
                                    fillRule="evenodd"
                                    d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                                    clipRule="evenodd"
                                  />
                                </svg>
                                {council.label}
                              </CommandItem>
                            ))}
                          </CommandGroup>
                        </CommandList>
                      </Command>
                    </PopoverContent>
                  </Popover>
                  {errors.medical_council && (
                    <p id="medical_council-error" className="text-sm text-destructive text-red-500">
                      {errors.medical_council}
                    </p>
                  )}
                  {!errors.medical_council && (
                    <p className="text-xs text-muted-foreground">
                      Type to search from State Medical Councils or National Medical Commission
                    </p>
                  )}
                </div>

                <div className="space-y-2">
                  <FileUpload
                    label="Registration certificate *"
                    accept=".pdf,.jpg,.jpeg,.png"
                    maxSize={5 * 1024 * 1024}
                    currentFile={kycFiles.registration?.name}
                    onFileSelect={(file) => {
                      setKycFiles((prev) => ({ ...prev, registration: file }))
                      if (errors.registration_file) {
                        setErrors((prev) => {
                          const next = { ...prev }
                          delete next.registration_file
                          return next
                        })
                      }
                    }}
                  />
                  {errors.registration_file ? (
                    <p className="text-sm text-destructive text-red-500">{errors.registration_file}</p>
                  ) : null}
                  <p className="text-xs text-muted-foreground">Upload PDF, JPG, JPEG, or PNG up to 5MB.</p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="clinic" className="text-sm font-medium">
                    Clinic (Optional)
                  </Label>
                  <Popover
                    open={openClinic}
                    onOpenChange={(open) => {
                      setOpenClinic(open)
                      if (open) fetchClinics()
                    }}
                  >
                    <PopoverTrigger asChild>
                      <Button
                        variant="outline"
                        role="combobox"
                        aria-expanded={openClinic}
                        disabled={isClinicsLoading}
                        className={`h-11 sm:h-12 w-full justify-between ${errors.clinic_id ? "border-destructive" : ""}`}
                        aria-invalid={!!errors.clinic_id}
                        aria-describedby={errors.clinic_id ? "clinic_id-error" : undefined}
                      >
                        {isClinicsLoading
                          ? "Loading clinics..."
                          : formData.clinic_id
                            ? clinics.find((clinic) => clinic.id === formData.clinic_id)?.name
                            : "Search and select your clinic (optional)..."}
                        <svg
                          className="ml-2 h-4 w-4 shrink-0 opacity-50"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                        </svg>
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent className="w-full p-0 bg-gray-100" align="start">
                      <Command>
                        <CommandInput placeholder="Type to search clinics..." />
                        <CommandList>
                          <CommandEmpty>No clinic found.</CommandEmpty>
                          <CommandGroup>
                            {clinics.length > 0 ? (
                              clinics.map((clinic) => (
                                <CommandItem
                                  key={clinic.id}
                                  value={clinic.name}
                                  onSelect={() => {
                                    setFormData((prev) => ({ ...prev, clinic_id: clinic.id }))
                                    setOpenClinic(false)
                                    if (errors.clinic_id) {
                                      setErrors((prev) => {
                                        const newErrors = { ...prev }
                                        delete newErrors.clinic_id
                                        return newErrors
                                      })
                                    }
                                  }}
                                >
                                  <svg
                                    className={`mr-2 h-4 w-4 ${
                                      formData.clinic_id === clinic.id ? "opacity-100" : "opacity-0"
                                    }`}
                                    fill="currentColor"
                                    viewBox="0 0 20 20"
                                  >
                                    <path
                                      fillRule="evenodd"
                                      d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                                      clipRule="evenodd"
                                    />
                                  </svg>
                                  {clinic.name}
                                </CommandItem>
                              ))
                            ) : (
                              <CommandItem disabled>No clinics available</CommandItem>
                            )}
                          </CommandGroup>
                        </CommandList>
                      </Command>
                    </PopoverContent>
                  </Popover>
                  {errors.clinic_id && (
                    <p id="clinic_id-error" className="text-sm text-destructive text-red-500">
                      {errors.clinic_id}
                    </p>
                  )}
                  {!errors.clinic_id && (
                    <p className="text-xs text-muted-foreground">
                      Type to search and select the clinic you are associated with
                    </p>
                  )}
                </div>
              </div>
            )}

            {currentStep === 4 && (
              <div className="space-y-4 sm:space-y-6">
                <div className="bg-gradient-to-r from-medical-blue/10 to-medical-teal/10 p-4 sm:p-6 rounded-lg border border-medical-blue/20">
                  <div className="flex items-center gap-3 mb-3">
                    <div className="w-8 h-8 medical-gradient rounded-lg flex items-center justify-center">
                      <ShieldIcon />
                    </div>
                    <h3 className="font-semibold text-foreground text-base sm:text-lg">System & Compliance</h3>
                  </div>
                  <p className="text-sm text-muted-foreground">
                    Please review and accept the Terms & Conditions, confirm you have read the Privacy Policy, and
                    provide consent for data storage and processing where consent is required.
                  </p>
                </div>

                <div className="space-y-6">
                  <div className="glass-card p-4 sm:p-6 rounded-lg border border-border/50">
                    <div className="flex items-start space-x-3">
                      <Checkbox
                        id="digital_consent"
                        checked={formData.digital_signature_consent}
                        onCheckedChange={(checked) => {
                          setFormData((prev) => ({ ...prev, digital_signature_consent: checked as boolean }))
                          if (errors.digital_consent) {
                            setErrors((prev) => {
                              const newErrors = { ...prev }
                              delete newErrors.digital_consent
                              return newErrors
                            })
                          }
                        }}
                        className="mt-1"
                        aria-invalid={!!errors.digital_consent}
                        aria-describedby={errors.digital_consent ? "digital_consent-error" : undefined}
                      />
                      <div className="space-y-2 flex-1">
                        <Label
                          htmlFor="digital_consent"
                          className="text-sm font-semibold leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 cursor-pointer"
                        >
                          Digital Signature Consent *
                        </Label>
                        <div className="text-xs text-muted-foreground space-y-2">
                          <p>
                            I consent to use digital signatures for medical documents and prescriptions as per
                            applicable regulations.
                          </p>
                        </div>
                        {errors.digital_consent && (
                          <p id="digital_consent-error" className="text-sm text-destructive text-red-500">
                            {errors.digital_consent}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="glass-card p-4 sm:p-6 rounded-lg border border-border/50">
                    <div className="flex items-start space-x-3">
                      <Checkbox
                        id="terms_conditions"
                        checked={formData.terms_conditions_accepted}
                        onCheckedChange={(checked) => {
                          setFormData((prev) => ({ ...prev, terms_conditions_accepted: checked as boolean }))
                          if (errors.terms_conditions) {
                            setErrors((prev) => {
                              const newErrors = { ...prev }
                              delete newErrors.terms_conditions
                              return newErrors
                            })
                          }
                        }}
                        className="mt-1"
                        aria-invalid={!!errors.terms_conditions}
                        aria-describedby={errors.terms_conditions ? "terms_conditions-error" : undefined}
                      />
                      <div className="space-y-2 flex-1">
                        <Label
                          htmlFor="terms_conditions"
                          className="text-sm font-semibold leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 cursor-pointer"
                        >
                          Terms & Conditions Acceptance *
                        </Label>
                        <div className="text-xs text-muted-foreground space-y-2">
                          <p>
                            I have read, understood, and agree to be bound by the{" "}
                            <Link
                              href="/terms-and-conditions/"
                              target="_blank"
                              className="text-medical-blue hover:text-medical-blue-light font-medium underline"
                            >
                              Terms & Conditions
                            </Link>{" "}
                            of BiggCare AI.
                          </p>
                          <p>
                            This includes acceptance of platform usage guidelines, professional conduct standards, and
                            liability terms for medical practice through this system.
                          </p>
                        </div>
                        {errors.terms_conditions && (
                          <p id="terms_conditions-error" className="text-sm text-destructive text-red-500">
                            {errors.terms_conditions}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="glass-card p-4 sm:p-6 rounded-lg border border-border/50">
                    <div className="flex items-start space-x-3">
                      <Checkbox
                        id="data_storage_consent"
                        checked={formData.data_storage_consent}
                        onCheckedChange={(checked) => {
                          setFormData((prev) => ({ ...prev, data_storage_consent: checked as boolean }))
                          if (errors.data_storage) {
                            setErrors((prev) => {
                              const newErrors = { ...prev }
                              delete newErrors.data_storage
                              return newErrors
                            })
                          }
                        }}
                        className="mt-1"
                        aria-invalid={!!errors.data_storage}
                        aria-describedby={errors.data_storage ? "data_storage-error" : undefined}
                      />
                      <div className="space-y-2 flex-1">
                        <Label
                          htmlFor="data_storage_consent"
                          className="text-sm font-semibold leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 cursor-pointer"
                        >
                          Consent for Data Storage and Processing *
                        </Label>
                        <div className="text-xs text-muted-foreground space-y-2">
                          <p>
                            I have read the{" "}
                            <Link
                              href="/privacy-policy/"
                              target="_blank"
                              className="text-medical-blue hover:text-medical-blue-light font-medium underline"
                            >
                              Privacy Policy
                            </Link>{" "}
                            and consent to the storage and processing of my personal, professional, and related
                            healthcare information for account onboarding, identity verification, clinical operations,
                            and platform functionality, where consent is required.
                          </p>
                          <p>
                            This consent covers data storage and processing. It is not a substitute for the Terms &
                            Conditions acceptance above.
                          </p>
                        </div>
                        {errors.data_storage && (
                          <p id="data_storage-error" className="text-sm text-destructive text-red-500">
                            {errors.data_storage}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="bg-gradient-to-r from-success-green/10 to-medical-teal/10 p-4 rounded-lg border border-success-green/20">
                    <div className="flex items-start gap-3">
                      <div className="w-6 h-6 success-gradient rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
                        <CheckCircleIcon />
                      </div>
                      <div>
                        <h5 className="font-semibold text-success-green text-sm mb-1">Data Security Commitment</h5>
                        <p className="text-xs text-muted-foreground">
                          We employ industry-standard security measures including AES-256 encryption, secure data
                          centers, regular security audits, and strict access controls to protect your information. Our
                          platform is designed to meet the highest standards of medical data security and privacy.
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {currentStep === 5 && (
              <div className="space-y-4 sm:space-y-6">
                <div className="bg-gradient-to-r from-medical-blue/10 to-success-green/10 p-4 sm:p-6 rounded-lg border border-medical-blue/20">
                  <div className="flex items-center gap-3 mb-3">
                    <div className="w-8 h-8 medical-gradient rounded-lg flex items-center justify-center">
                      <CheckCircleIcon />
                    </div>
                    <h3 className="font-semibold text-foreground text-base sm:text-lg">Review Your Information</h3>
                  </div>
                  <p className="text-sm text-muted-foreground">
                    Please review all the information you've provided. You can edit any section by clicking the edit
                    button.
                  </p>
                </div>

                {/* Personal Information Section */}
                <div className="glass-card p-4 sm:p-6 rounded-lg border border-border/50">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 medical-gradient rounded-lg flex items-center justify-center">
                        <UserIcon />
                      </div>
                      <h4 className="font-semibold text-foreground">Personal Information</h4>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setCurrentStep(1)}
                      className="text-medical-blue hover:text-medical-blue-light hover:bg-medical-blue/10"
                    >
                      <EditIcon />
                      <span className="ml-1">Edit</span>
                    </Button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">First Name</p>
                      <p className="font-medium">{formData.user.first_name || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Last Name</p>
                      <p className="font-medium">{formData.user.last_name || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Mobile Number</p>
                      <p className="font-medium">{formData.user.username || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Email</p>
                      <p className="font-medium break-all">{formData.user.email || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Date of Birth</p>
                      <p className="font-medium">{formData.dob || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Gender</p>
                      <p className="font-medium">{getGenderLabel(formData.gender) || "-"}</p>
                    </div>
                    <div className="space-y-1 sm:col-span-2">
                      <p className="text-muted-foreground text-xs">Secondary Mobile</p>
                      <p className="font-medium">{formData.secondary_mobile_number || "Not provided"}</p>
                    </div>
                  </div>
                </div>

                {/* Government IDs Section */}
                <div className="glass-card p-4 sm:p-6 rounded-lg border border-border/50">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 medical-gradient rounded-lg flex items-center justify-center">
                        <FileTextIcon />
                      </div>
                      <h4 className="font-semibold text-foreground">Government IDs</h4>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setCurrentStep(2)}
                      className="text-medical-blue hover:text-medical-blue-light hover:bg-medical-blue/10"
                    >
                      <EditIcon />
                      <span className="ml-1">Edit</span>
                    </Button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Aadhar Card Number</p>
                      <p className="font-medium font-mono">{formData.government_ids.aadhar_card_number || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Aadhaar Card File</p>
                      <p className="font-medium">{kycFiles.aadhaar?.name || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">PAN Card Number</p>
                      <p className="font-medium font-mono">{formData.government_ids.pan_card_number || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">PAN Card File</p>
                      <p className="font-medium">{kycFiles.pan?.name || "-"}</p>
                    </div>
                  </div>
                </div>

                {/* Medical Registration Section */}
                <div className="glass-card p-4 sm:p-6 rounded-lg border border-border/50">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 medical-gradient rounded-lg flex items-center justify-center">
                        <ShieldIcon />
                      </div>
                      <h4 className="font-semibold text-foreground">Medical Registration</h4>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setCurrentStep(3)}
                      className="text-medical-blue hover:text-medical-blue-light hover:bg-medical-blue/10"
                    >
                      <EditIcon />
                      <span className="ml-1">Edit</span>
                    </Button>
                  </div>
                  <div className="grid grid-cols-1 gap-4 text-sm">
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Medical Registration Number</p>
                      <p className="font-medium font-mono">
                        {formData.registration.medical_registration_number || "-"}
                      </p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Medical Council</p>
                      <p className="font-medium">
                        {getMedicalCouncilName(formData.registration.medical_council) || "-"}
                      </p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Registration Certificate</p>
                      <p className="font-medium">{kycFiles.registration?.name || "-"}</p>
                    </div>
                    <div className="space-y-1">
                      <p className="text-muted-foreground text-xs">Clinic</p>
                      <p className="font-medium">{getClinicName(formData.clinic_id)}</p>
                    </div>
                  </div>
                </div>

                {/* System & Compliance Section */}
                <div className="glass-card p-4 sm:p-6 rounded-lg border border-border/50">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 medical-gradient rounded-lg flex items-center justify-center">
                        <SparklesIcon />
                      </div>
                      <h4 className="font-semibold text-foreground">System & Compliance</h4>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setCurrentStep(4)}
                      className="text-medical-blue hover:text-medical-blue-light hover:bg-medical-blue/10"
                    >
                      <EditIcon />
                      <span className="ml-1">Edit</span>
                    </Button>
                  </div>
                  <div className="space-y-3 text-sm">
                    <div className="flex items-center gap-2">
                      {formData.digital_signature_consent ? (
                        <Badge className="success-gradient text-white">
                          <CheckCircleIcon />
                          <span className="ml-1">Accepted</span>
                        </Badge>
                      ) : (
                        <Badge variant="destructive">Not Accepted</Badge>
                      )}
                      <span className="text-muted-foreground">Digital Signature Consent</span>
                    </div>
                    <div className="flex items-center gap-2">
                      {formData.terms_conditions_accepted ? (
                        <Badge className="success-gradient text-white">
                          <CheckCircleIcon />
                          <span className="ml-1">Accepted</span>
                        </Badge>
                      ) : (
                        <Badge variant="destructive">Not Accepted</Badge>
                      )}
                      <span className="text-muted-foreground">Terms & Conditions</span>
                    </div>
                    <div className="flex items-center gap-2">
                      {formData.data_storage_consent ? (
                        <Badge className="success-gradient text-white">
                          <CheckCircleIcon />
                          <span className="ml-1">Accepted</span>
                        </Badge>
                      ) : (
                        <Badge variant="destructive">Not Accepted</Badge>
                      )}
                      <span className="text-muted-foreground">Data Storage and Processing Consent</span>
                    </div>
                  </div>
                </div>

                <div className="bg-gradient-to-r from-success-green/10 to-medical-teal/10 p-4 rounded-lg border border-success-green/20">
                  <div className="flex items-start gap-3">
                    <div className="w-6 h-6 success-gradient rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
                      <CheckCircleIcon />
                    </div>
                    <div>
                      <h5 className="font-semibold text-success-green text-sm mb-1">Ready to Submit</h5>
                      <p className="text-xs text-muted-foreground">
                        By clicking "Submit Registration", you confirm that all the information provided is accurate and
                        complete. Your application will be reviewed by our admin team within 24-48 hours.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            )}

            <div className="flex flex-col sm:flex-row justify-between gap-3 sm:gap-4 pt-6 sm:pt-8 border-t border-border/50">
              <Button
                variant="outline"
                onClick={prevStep}
                disabled={currentStep === 1}
                className="flex items-center justify-center gap-2 glass-card hover:bg-accent/50 py-3 sm:py-4 px-4 sm:px-6 text-sm sm:text-base font-semibold transition-all duration-300 disabled:opacity-50 order-2 sm:order-1 border-[#673147] text-[#673147] hover:bg-[#673147]/10 bg-transparent"
              >
                <ArrowLeftIcon />
                Previous
              </Button>

              {currentStep < steps.length ? (
                <Button
                  onClick={nextStep}
                  className="flex items-center justify-center gap-2 medical-gradient hover:opacity-90 text-white py-3 sm:py-4 px-4 sm:px-6 text-sm sm:text-base font-semibold shadow-lg hover:shadow-xl transition-all duration-300 order-1 sm:order-2 bg-[#4B0082] hover:bg-[#3a0068]"
                >
                  Next
                  <ArrowRightIcon />
                </Button>
              ) : (
                <Button
                  type="button"
                  onClick={handleSubmit}
                  disabled={isSubmitting}
                  className="flex items-center justify-center gap-2 success-gradient hover:opacity-90 text-white py-3 sm:py-4 px-4 sm:px-6 text-sm sm:text-base font-semibold shadow-lg hover:shadow-xl transition-all duration-300 disabled:opacity-70 order-1 sm:order-2 bg-[#4B0082] hover:bg-[#3a0068]"
                >
                  {isSubmitting ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                      Submitting...
                    </>
                  ) : (
                    <>
                      Submit Registration
                      <CheckCircleIcon />
                    </>
                  )}
                </Button>
              )}
            </div>
          </CardContent>
        </Card>

        <div className="text-center mt-4 sm:mt-8 animate-fade-in" style={{ animationDelay: "0.4s" }}>
          <div className="glass-card rounded-xl p-3 sm:p-4 max-w-2xl mx-auto">
            <p className="text-xs sm:text-sm leading-relaxed">
              By registering, you agree to our{" "}
              <Link href="/terms-and-conditions/" className="text-medical-blue hover:text-medical-blue-light transition-colors font-medium">
                Terms & Conditions
              </Link>{" "}
              and{" "}
              <Link href="/privacy-policy/" className="text-medical-blue hover:text-medical-blue-light transition-colors font-medium">
                Privacy Policy
              </Link>
              .
              <br className="hidden sm:block" />
              <span className="block sm:inline mt-1 sm:mt-0">
                Need help? Contact support at{" "}
                <a
                  href="mailto:support@emr-platform.com"
                  className="text-medical-blue hover:text-medical-blue-light transition-colors font-medium"
                >
                  support@emr-platform.com
                </a>
              </span>
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
export default DoctorOnboarding
