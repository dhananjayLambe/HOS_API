"use client"

import { Calendar, MessageSquare, Search } from "lucide-react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { NotificationDropdown } from "@/components/notification-dropdown"
import { UserNav } from "@/components/user-nav"
import { BrandLockup } from "@/components/brand/brand-lockup"

export function DoctorHeader() {
  return (
    <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-16 items-center justify-between">
        <div className="flex items-center gap-2 md:gap-4">
          <Link href="/doctor-dashboard" className="flex items-center">
            <BrandLockup size="sm" />
          </Link>
          <div className="hidden md:flex">
            <div className="relative">
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input type="search" placeholder="Search patients, records..." className="w-[300px] pl-8" />
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button variant="ghost" size="icon" asChild>
            <Link href="/appointments">
              <Calendar className="h-5 w-5" />
              <span className="sr-only">Calendar</span>
            </Link>
          </Button>
          <Button variant="ghost" size="icon" asChild>
            <Link href="/messages">
              <MessageSquare className="h-5 w-5" />
              <span className="sr-only">Messages</span>
            </Link>
          </Button>
          <NotificationDropdown />
          <UserNav />
        </div>
      </div>
    </header>
  )
}
